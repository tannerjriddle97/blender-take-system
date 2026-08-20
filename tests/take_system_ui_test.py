"""Headless regression tests for the Phase 3 Take Manager APIs."""

import sys
from pathlib import Path

import bpy


WORKSPACE = Path(__file__).resolve().parents[1]
if str(WORKSPACE) not in sys.path:
    sys.path.insert(0, str(WORKSPACE))

import blender_take_system
from blender_take_system import engine, operators, ui


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def clear_scene():
    for datablock in tuple(bpy.data.objects):
        bpy.data.objects.remove(datablock, do_unlink=True)
    for datablock in tuple(bpy.data.meshes):
        if datablock.users == 0:
            bpy.data.meshes.remove(datablock)


def make_mesh_object(scene, name):
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(
        ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
        (),
        ((0, 1, 2),),
    )
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj


def take_index(scene, take_uuid):
    for index, take in enumerate(scene.take_system.takes):
        if take.uuid == take_uuid:
            return index
    raise AssertionError(f"Take is not in the scene collection: {take_uuid}")


def expect_hierarchy_error(callback, message):
    try:
        callback()
    except engine.TakeHierarchyError:
        return
    raise AssertionError(message)


def expect_operator_rejection(callback, expected_text, message):
    """Accept Blender's version-dependent CANCELLED/error-report behavior."""

    try:
        result = callback()
    except RuntimeError as exc:
        require(
            expected_text in str(exc),
            f"{message}: unexpected operator error: {exc}",
        )
        return
    require(result == {"CANCELLED"}, f"{message}: got {result}")


blender_take_system.register()
try:
    clear_scene()
    scene = bpy.context.scene
    state = scene.take_system
    main = engine.ensure_main_take(scene)
    main_uuid = main.uuid

    control = make_mesh_object(scene, "TS_UI_Control")
    control.hide_render = False

    # Store one inherited baseline and one child value so selection changes can
    # be distinguished from an actual take application.
    take_a = engine.create_take(
        scene,
        name="A",
        parent_uuid=main_uuid,
        make_active=True,
    )
    take_a_uuid = take_a.uuid
    engine.capture_override(scene, control, "hide_render", take_a_uuid)
    control.hide_render = True
    engine.capture_override(scene, control, "hide_render", take_a_uuid)
    require(control.hide_render, "A's test value was not set")

    internal_override_counts = tuple(
        len(take.overrides) for take in state.takes
    )
    try:
        engine.capture_override(
            scene,
            scene,
            "take_system.active_take_uuid",
            take_a_uuid,
        )
    except engine.TakePathError:
        pass
    else:
        raise AssertionError("Take System state was accepted as an override")
    require(
        tuple(len(take.overrides) for take in state.takes)
        == internal_override_counts,
        "Rejected self-referential capture mutated override records",
    )

    take_b = engine.create_take(
        scene,
        name="B",
        parent_uuid=main_uuid,
        make_active=False,
    )
    take_b_uuid = take_b.uuid
    state.active_take_index = take_index(scene, take_b_uuid)
    require(
        engine.selected_take(scene).uuid == take_b_uuid,
        "The UI selection did not resolve to B",
    )
    require(
        state.active_take_uuid == take_a_uuid,
        "Selecting B changed the applied take identity",
    )
    require(
        control.hide_render,
        "Selecting B changed live scene state without an apply operation",
    )

    result = bpy.ops.take_system.apply_selected_take("EXEC_DEFAULT")
    require(result == {"FINISHED"}, f"Apply-selected failed: {result}")
    require(
        state.active_take_uuid == take_b_uuid,
        "Apply-selected did not make B the applied take",
    )
    require(
        not control.hide_render,
        "Apply-selected did not resolve B's inherited Main value",
    )

    # Add Take is specifically driven by the manager selection, not by a
    # separately applied take UUID.
    state.active_take_index = take_index(scene, take_b_uuid)
    result = bpy.ops.take_system.add_take(
        "EXEC_DEFAULT",
        name="B Child",
    )
    require(result == {"FINISHED"}, f"Add Take operator failed: {result}")
    take_b_child = engine.active_take(scene)
    take_b_child_uuid = take_b_child.uuid
    require(
        take_b_child.parent_uuid == take_b_uuid,
        "Add Take did not use the UI-selected take as its parent",
    )

    # Add A's child after B's child. Collection order now differs from tree
    # order, which makes this a meaningful preorder regression.
    take_a_child = engine.create_take(
        scene,
        name="A Child",
        parent_uuid=take_a_uuid,
        make_active=False,
    )
    take_a_child_uuid = take_a_child.uuid
    take_a_child.include_in_render = False
    take_a_child.render_output_path = "//renders/a_child"
    take_a_grandchild = engine.create_take(
        scene,
        name="A Grandchild",
        parent_uuid=take_a_child_uuid,
        make_active=False,
    )
    take_a_grandchild_uuid = take_a_grandchild.uuid
    take_a_grandchild.render_output_path = "//renders/a_grandchild"
    rows = engine.take_hierarchy_rows(scene)
    require(
        [row.take.name for row in rows]
        == [
            "Main",
            "A",
            "A Child",
            "A Grandchild",
            "B",
            "B Child",
        ],
        "Take Manager hierarchy is not stable depth-first preorder",
    )
    require(
        [row.depth for row in rows] == [0, 1, 2, 3, 1, 2],
        "Take Manager hierarchy depths are incorrect",
    )
    require(
        all(not row.issue for row in rows),
        "A valid hierarchy was reported as damaged",
    )

    # Duplicating copies the complete selected subtree. Stable target
    # references remain shared while take, child, and override identities are
    # fresh.
    take_a = engine.find_take(scene, take_a_uuid)
    source_override = take_a.overrides[0]
    source_override_uuid = source_override.uuid
    source_ref_uuid = source_override.target_ref_uuid
    source_target_pointer = source_override.target_id.as_pointer()
    result = bpy.ops.take_system.duplicate_take(
        "EXEC_DEFAULT",
        take_uuid=take_a_uuid,
    )
    require(result == {"FINISHED"}, f"Duplicate operator failed: {result}")
    duplicate = engine.active_take(scene)
    duplicate_uuid = duplicate.uuid
    require(
        duplicate_uuid != take_a_uuid and duplicate.parent_uuid == main_uuid,
        "Duplicate identity or sibling parent is incorrect",
    )
    require(
        len(duplicate.overrides) == 1,
        "Duplicate did not copy exactly the source's direct override",
    )
    duplicate_override = duplicate.overrides[0]
    require(
        duplicate_override.uuid != source_override_uuid,
        "Duplicate reused the source override UUID",
    )
    require(
        duplicate_override.target_ref_uuid == source_ref_uuid,
        "Duplicate changed the stable target reference",
    )
    require(
        duplicate_override.target_id.as_pointer() == source_target_pointer,
        "Duplicate did not preserve the referenced target datablock",
    )
    duplicate_children = [
        take for take in state.takes if take.parent_uuid == duplicate_uuid
    ]
    require(
        len(duplicate_children) == 1,
        "Duplicate did not copy the source's child hierarchy",
    )
    duplicate_child = duplicate_children[0]
    require(
        duplicate_child.uuid != take_a_child_uuid
        and duplicate_child.parent_uuid == duplicate_uuid
        and not duplicate_child.include_in_render
        and duplicate_child.render_output_path == "//renders/a_child",
        "Duplicated child identity, parent, or local metadata is incorrect",
    )
    duplicate_grandchildren = [
        take
        for take in state.takes
        if take.parent_uuid == duplicate_child.uuid
    ]
    require(
        len(duplicate_grandchildren) == 1
        and duplicate_grandchildren[0].uuid != take_a_grandchild_uuid
        and duplicate_grandchildren[0].parent_uuid == duplicate_child.uuid
        and duplicate_grandchildren[0].render_output_path
        == "//renders/a_grandchild",
        "Duplicate did not recursively remap the grandchild hierarchy",
    )
    require(
        control.hide_render,
        "Duplicating and applying A did not restore A's stored value",
    )

    # A strict apply failure during duplication must remove the partial copy
    # and preserve a manager selection that differs from the applied take.
    state.active_take_index = take_index(scene, take_b_uuid)
    failed_duplicate_active_uuid = state.active_take_uuid
    failed_duplicate_selected_uuid = engine.selected_take(scene).uuid
    failed_duplicate_take_count = len(state.takes)
    source_override.data_path = "definitely_missing_property"
    try:
        engine.duplicate_take(scene, take_a_uuid, make_active=True)
    except engine.TakeSystemError:
        pass
    else:
        raise AssertionError("Broken duplicate unexpectedly applied")
    finally:
        source_override.data_path = "hide_render"
    require(
        len(state.takes) == failed_duplicate_take_count,
        "Failed duplication left a partial take behind",
    )
    require(
        state.active_take_uuid == failed_duplicate_active_uuid,
        "Failed duplication changed the applied take",
    )
    require(
        engine.selected_take(scene).uuid == failed_duplicate_selected_uuid,
        "Failed duplication overwrote the independent UI selection",
    )

    # Exercise a valid UI reparent operation, then the engine-level constraints
    # used by both the operator dialog and mutation API.
    result = bpy.ops.take_system.reparent_take(
        "EXEC_DEFAULT",
        take_uuid=take_a_child_uuid,
        parent_uuid=take_b_uuid,
    )
    require(result == {"FINISHED"}, f"Reparent operator failed: {result}")
    require(
        engine.find_take(scene, take_a_child_uuid).parent_uuid == take_b_uuid,
        "Valid reparent did not update the parent UUID",
    )
    expect_hierarchy_error(
        lambda: engine.reparent_take(scene, take_b_uuid, take_a_child_uuid),
        "Reparenting a take below its descendant was accepted",
    )
    expect_hierarchy_error(
        lambda: engine.reparent_take(scene, take_a_uuid, take_a_uuid),
        "Self-parenting was accepted",
    )
    expect_hierarchy_error(
        lambda: engine.reparent_take(scene, main_uuid, take_a_uuid),
        "Reparenting Main was accepted",
    )
    require(
        engine.find_take(scene, take_b_uuid).parent_uuid == main_uuid,
        "Rejected reparent operation mutated B",
    )
    require(
        engine.find_take(scene, main_uuid).parent_uuid == "",
        "Rejected reparent operation mutated Main",
    )

    # Deletion adopts direct children into the deleted take's parent.
    delete_parent = engine.create_take(
        scene,
        name="Delete Parent",
        parent_uuid=take_a_uuid,
        make_active=False,
    )
    delete_parent_uuid = delete_parent.uuid
    delete_child = engine.create_take(
        scene,
        name="Delete Child",
        parent_uuid=delete_parent_uuid,
        make_active=False,
    )
    delete_child_uuid = delete_child.uuid
    result = bpy.ops.take_system.delete_take(
        "EXEC_DEFAULT",
        take_uuid=delete_parent_uuid,
    )
    require(result == {"FINISHED"}, f"Delete operator failed: {result}")
    require(
        engine.find_take(scene, delete_parent_uuid) is None,
        "Delete operator left the requested take in the collection",
    )
    require(
        engine.find_take(scene, delete_child_uuid).parent_uuid == take_a_uuid,
        "Deleted take's child was not adopted by the surviving parent",
    )

    # Main baselines cannot disappear while any child has the same stable
    # reference. Removing an active local override must immediately reapply the
    # inherited value.
    main = engine.find_take(scene, main_uuid)
    take_a = engine.find_take(scene, take_a_uuid)
    duplicate = engine.find_take(scene, duplicate_uuid)
    main_override_uuid = main.overrides[0].uuid
    take_a_override_uuid = take_a.overrides[0].uuid
    duplicate_override_uuid = duplicate.overrides[0].uuid

    expect_operator_rejection(
        lambda: bpy.ops.take_system.remove_override(
            "EXEC_DEFAULT",
            take_uuid=main_uuid,
            override_uuid=main_override_uuid,
        ),
        "Remove descendant overrides",
        "Main baseline removal was not blocked while descendants use it",
    )
    require(len(main.overrides) == 1, "Blocked Main removal changed its records")

    state.active_override_index = 99
    result = bpy.ops.take_system.remove_override(
        "EXEC_DEFAULT",
        take_uuid=duplicate_uuid,
        override_uuid=duplicate_override_uuid,
    )
    require(result == {"FINISHED"}, f"Active override removal failed: {result}")
    require(
        state.active_take_uuid == duplicate_uuid,
        "Removing an override changed the active take identity",
    )
    require(
        not control.hide_render,
        "Removing the active local override did not reapply Main inheritance",
    )
    require(
        state.active_override_index == 0,
        "Override selection index was not clamped after removal",
    )

    expect_operator_rejection(
        lambda: bpy.ops.take_system.remove_override(
            "EXEC_DEFAULT",
            take_uuid=main_uuid,
            override_uuid=main_override_uuid,
        ),
        "Remove descendant overrides",
        "Main baseline removal ignored a remaining descendant override",
    )
    result = bpy.ops.take_system.remove_override(
        "EXEC_DEFAULT",
        take_uuid=take_a_uuid,
        override_uuid=take_a_override_uuid,
    )
    require(result == {"FINISHED"}, f"Child override removal failed: {result}")
    result = bpy.ops.take_system.remove_override(
        "EXEC_DEFAULT",
        take_uuid=main_uuid,
        override_uuid=main_override_uuid,
    )
    require(
        result == {"FINISHED"},
        f"Unreferenced Main baseline removal failed: {result}",
    )
    require(
        len(main.overrides) == 0,
        "Unreferenced Main baseline remained after removal",
    )

    # Headless registration and metadata checks catch packaging/registration
    # regressions without depending on a visible Blender window.
    for ui_class in (
        ui.TS_UL_takes,
        ui.TS_UL_overrides,
        ui.TS_PT_take_master_render,
        ui.TS_PT_take_manager,
        ui.TS_PT_take_batch_render,
        ui.TS_PT_take_overrides,
    ):
        require(
            ui_class.is_registered,
            f"{ui_class.__name__} is not registered",
        )
    # An allowlist alone cannot catch a panel that was written but never added
    # to ui.CLASSES, which is how v0.7.0 shipped two unregistered panels. Also
    # assert the inverse: nothing declared may be left out.
    declared_ui_classes = [
        getattr(ui, attribute)
        for attribute in dir(ui)
        if attribute.startswith(("TS_PT_", "TS_UL_"))
    ]
    require(
        declared_ui_classes,
        "No UI classes were discovered in the ui module",
    )
    unregistered = sorted(
        ui_class.__name__
        for ui_class in declared_ui_classes
        if not ui_class.is_registered
    )
    require(
        not unregistered,
        "ui.py declares UI classes that never register: "
        + ", ".join(unregistered),
    )
    require(
        all(ui_class in ui.CLASSES for ui_class in declared_ui_classes),
        "A declared UI class is missing from ui.CLASSES",
    )
    require(
        ui.TS_PT_take_manager.bl_space_type == "PROPERTIES"
        and ui.TS_PT_take_manager.bl_region_type == "WINDOW"
        and ui.TS_PT_take_manager.bl_context == "scene",
        "Take Manager is not registered in Properties > Scene",
    )
    require(
        ui.TS_PT_take_master_render.bl_order
        < ui.TS_PT_take_manager.bl_order
        < ui.TS_PT_take_batch_render.bl_order
        < ui.TS_PT_take_overrides.bl_order,
        "Take System panels do not follow the intended task hierarchy",
    )
    for panel in (
        ui.TS_PT_take_batch_render,
        ui.TS_PT_take_overrides,
    ):
        require(
            "DEFAULT_CLOSED" in panel.bl_options,
            f"{panel.__name__} does not use progressive disclosure",
        )
    require(
        "Add Take" in ui.TS_PT_take_manager.draw.__code__.co_consts
        and "Top-Level" not in ui.TS_PT_take_manager.draw.__code__.co_consts
        and "Child" not in ui.TS_PT_take_manager.draw.__code__.co_consts,
        "Take Manager does not expose one selection-driven Add Take action",
    )
    require(
        "take_system.open_take_settings"
        in ui.TS_UL_takes.draw_item.__code__.co_consts,
        "Take rows do not expose camera/render settings launchers",
    )
    # Clearing render groups also clears the take's batch-output override, so
    # unchecking every group in the render dialog is not an equivalent path.
    # This button is documented and must stay reachable from a live panel.
    require(
        "take_system.clear_render_settings"
        in ui.TS_PT_take_manager.draw.__code__.co_consts,
        "Take Manager does not expose Inherit All Render Groups",
    )
    # The button's enablement must track the same state its label advertises:
    # a batch-output override alone is a direct Output group and must be
    # clearable, because the render dialog's group toggles never clear it.
    inherit_probe = engine.create_take(
        scene,
        "Inherit Probe",
        parent_uuid=engine.ensure_main_take(scene).uuid,
        make_active=False,
    )
    inherit_probe_uuid = inherit_probe.uuid
    require(
        not engine.take_has_render_settings(scene, inherit_probe)
        and not engine.direct_render_profile_groups(scene, inherit_probe),
        "A fresh take already reports direct render settings",
    )
    engine.find_take(scene, inherit_probe_uuid).render_output_path = "//probe.png"
    inherit_probe = engine.find_take(scene, inherit_probe_uuid)
    require(
        engine.take_has_render_settings(scene, inherit_probe)
        and engine.RENDER_GROUP_OUTPUT
        in engine.direct_render_profile_groups(scene, inherit_probe),
        "A batch-output override is not reported as a direct Output group",
    )
    require(
        engine.take_has_render_settings(scene, inherit_probe)
        == bool(engine.direct_render_profile_groups(scene, inherit_probe)),
        "Inherit button enablement disagrees with the direct-groups label",
    )
    engine.delete_take(scene, inherit_probe_uuid)
    # Resolving the take tree is O(takes); doing it per row made a redraw
    # O(takes squared). filter_items must resolve once and cache for draw_item.
    hierarchy_calls = []
    real_hierarchy_rows = engine.take_hierarchy_rows

    def counting_hierarchy_rows(target_scene):
        hierarchy_calls.append(target_scene)
        return real_hierarchy_rows(target_scene)

    class _FilterHost:
        # UILists cannot be instantiated from Python; filter_items only needs
        # bitflag_filter_item and somewhere to stash the cache.
        bitflag_filter_item = 1 << 30

    filter_host = _FilterHost()
    engine.take_hierarchy_rows = counting_hierarchy_rows
    try:
        ui.TS_UL_takes.filter_items(
            filter_host,
            bpy.context,
            scene.take_system,
            "takes",
        )
    finally:
        engine.take_hierarchy_rows = real_hierarchy_rows
    require(
        len(hierarchy_calls) == 1,
        f"filter_items resolved the take tree {len(hierarchy_calls)} times",
    )
    require(
        getattr(filter_host, "_row_cache", None)
        and len(filter_host._row_cache) == len(scene.take_system.takes),
        "filter_items did not cache a hierarchy row for every take",
    )
    require(
        all(
            take.uuid in filter_host._row_cache
            for take in scene.take_system.takes
        ),
        "draw_item would miss its cached row for at least one take",
    )
    # Reading several resolved Scene values must share one resolution pass.
    resolve_calls = []
    real_resolve_take = engine.resolve_take

    def counting_resolve_take(*args, **kwargs):
        resolve_calls.append(args)
        return real_resolve_take(*args, **kwargs)

    engine.resolve_take = counting_resolve_take
    try:
        overview = ui._render_profile_overview(scene, engine.ensure_main_take(scene))
    finally:
        engine.resolve_take = real_resolve_take
    require(
        len(resolve_calls) == 1,
        f"Render overview resolved the take {len(resolve_calls)} times",
    )
    require(
        set(overview) == set(ui._OVERVIEW_PATHS),
        "Render overview lost a reported field",
    )
    for operator_class in (
        operators.TS_OT_apply_selected_take,
        operators.TS_OT_duplicate_take,
        operators.TS_OT_delete_take,
        operators.TS_OT_reparent_take,
        operators.TS_OT_remove_override,
        operators.TS_OT_open_manager,
        operators.TS_OT_open_take_settings,
        operators.TS_OT_configure_take_camera,
        operators.TS_OT_clear_take_camera,
        operators.TS_OT_edit_render_profile,
        operators.TS_OT_capture_render_settings,
        operators.TS_OT_clear_render_settings,
        operators.TS_OT_set_batch_inclusion,
        operators.TS_OT_preflight_batch,
        operators.TS_OT_render_included_takes,
    ):
        require(
            operator_class.is_registered,
            f"{operator_class.__name__} is not registered",
        )

    print("TAKE_SYSTEM_UI_OK")
finally:
    blender_take_system.unregister()
