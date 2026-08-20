"""Dockable Blender UI for browsing and editing scene-local takes."""

import os

import bpy

from . import engine, recent, recording


def _take_row(scene, take_uuid):
    for row in engine.take_hierarchy_rows(scene):
        if row.take.uuid == take_uuid:
            return row
    return None


def _override_target_text(override):
    try:
        target = override.target_id
    except ReferenceError:
        target = None
    if target is not None:
        try:
            return f"{target.bl_rna.name}: {target.name_full}", False
        except (AttributeError, ReferenceError):
            pass
    target_type = override.target_id_type or "Datablock"
    target_name = override.target_id_name or "<missing>"
    return f"{target_type}: {target_name}", True


def _override_value_text(override):
    try:
        target = override.target_id
        if engine.is_layer_collection_exclude_path(
            target,
            override.data_path,
        ):
            return (
                "Disabled"
                if bool(engine.decoded_override_value(override))
                else "Enabled"
            )
        return engine.override_value_as_text(override)
    except (
        engine.TakeSystemError,
        AttributeError,
        ReferenceError,
        TypeError,
        ValueError,
    ) as exc:
        return f"<unreadable: {exc}>"


_OVERVIEW_PATHS = {
    "engine": "render.engine",
    "resolution_x": "render.resolution_x",
    "resolution_y": "render.resolution_y",
    "resolution_percentage": "render.resolution_percentage",
    "file_format": "render.image_settings.file_format",
    "filepath": "render.filepath",
}


def _render_profile_overview(scene, take):
    """Return a compact, read-only overview of one resolved render profile."""

    values = engine.resolved_scene_values(
        scene,
        take.uuid,
        tuple(_OVERVIEW_PATHS.values()),
        repair=False,
    )
    return {
        name: values[data_path]
        for name, data_path in _OVERVIEW_PATHS.items()
    }


def _draw_render_profile_overview(layout, overview):
    layout.label(
        text=(
            f"{overview['engine']} | "
            f"{overview['resolution_x']} x {overview['resolution_y']} "
            f"@ {overview['resolution_percentage']}% | "
            f"{overview['file_format']}"
        ),
        icon="SCENE_DATA",
    )


def _draw_capture_controls(layout, scene, selected):
    state = scene.take_system
    capture_box = layout.box()
    capture_box.label(text="Capture Changes", icon="REC")
    capture_box.label(
        text=recording.recording_status_text(scene),
        icon="REC",
    )

    recording_eligible = (
        selected is not None
        and not selected.is_main
        and selected.uuid == state.active_take_uuid
    )
    recording_row = capture_box.row(align=True)
    recording_row.enabled = recording_eligible
    toggle_recording = recording_row.operator(
        "take_system.toggle_recording",
        text=(
            "Stop Recording"
            if selected is not None and selected.is_recording
            else "Start Recording"
        ),
        icon="REC",
        depress=bool(selected is not None and selected.is_recording),
    )
    if selected is not None:
        toggle_recording.take_uuid = selected.uuid
    flush_row = recording_row.row(align=True)
    flush_row.enabled = recording.active_take(scene) is not None
    flush_row.operator(
        "take_system.flush_recording",
        text="Commit Pending",
        icon="CHECKMARK",
    )

    capture_box.separator()
    capture_box.label(
        text=f"Recent: {recent.action_summary(scene)}",
        icon="RECOVER_LAST",
    )
    recent_row = capture_box.row()
    recent_row.enabled = (
        recording_eligible and recording.active_take(scene) is None
    )
    recent_row.operator(
        "take_system.capture_recent_action",
        text="Capture Most Recent Action",
        icon="DECORATE_OVERRIDE",
    )

    if not recording_eligible:
        capture_box.label(
            text="Apply a non-Main take to capture changes.",
            icon="INFO",
        )
    elif recording.active_take(scene) is not None:
        capture_box.label(
            text="Automatic recording captures supported changes.",
            icon="INFO",
        )


class TS_UL_takes(bpy.types.UIList):
    """Depth-first hierarchy view backed by the scene's take collection."""

    bl_idname = "TS_UL_takes"

    def filter_items(self, context, data, propname):
        items = getattr(data, propname)
        flags = [self.bitflag_filter_item] * len(items)
        self._row_cache = {}
        if not items:
            return flags, []
        try:
            rows = engine.take_hierarchy_rows(context.scene)
        except (engine.TakeSystemError, AttributeError, ReferenceError):
            return flags, []
        # Blender runs filter_items once per redraw, immediately before the
        # draw_item pass. Resolving the tree here keeps one rebuild per redraw
        # instead of one per visible row.
        self._row_cache = {row.take.uuid: row for row in rows}
        new_order = list(range(len(items)))
        for display_index, hierarchy_row in enumerate(rows):
            if hierarchy_row.collection_index < len(new_order):
                new_order[hierarchy_row.collection_index] = display_index
        return flags, new_order

    def draw_item(
        self,
        context,
        layout,
        data,
        item,
        icon,
        active_data,
        active_propname,
        index=0,
        flt_flag=0,
    ):
        del data, icon, active_data, active_propname, index, flt_flag
        scene = context.scene
        state = scene.take_system
        # filter_items caches the resolved tree immediately before this pass.
        # Fall back per row, not all-or-nothing: a missing or partial cache
        # must not silently flatten the hierarchy indentation to depth 0.
        cache = getattr(self, "_row_cache", None)
        hierarchy_row = cache.get(item.uuid) if cache else None
        if hierarchy_row is None:
            hierarchy_row = _take_row(scene, item.uuid)
        depth = hierarchy_row.depth if hierarchy_row is not None else 0
        issue = hierarchy_row.issue if hierarchy_row is not None else ""

        row = layout.row(align=True)
        for _unused in range(depth):
            row.separator()

        applied = item.uuid == state.active_take_uuid
        apply_slot = row.row(align=True)
        apply_slot.operator_context = "EXEC_DEFAULT"
        apply_operator = apply_slot.operator(
            "take_system.apply_take",
            text="",
            icon="RADIOBUT_ON" if applied else "RADIOBUT_OFF",
            emboss=False,
        )
        apply_operator.take_uuid = item.uuid

        if item.is_main:
            row.label(text=item.name, icon="HOME")
        else:
            row.prop(item, "name", text="", emboss=False)

        if issue:
            row.label(text="", icon="ERROR")

        row.label(text=str(len(item.overrides)), icon="DECORATE")
        settings = row.row(align=True)
        settings.enabled = not bool(issue)
        camera = settings.operator(
            "take_system.open_take_settings",
            text="",
            icon="CAMERA_DATA",
            depress=engine.direct_camera_override(scene, item) is not None,
        )
        camera.take_uuid = item.uuid
        camera.settings_kind = "CAMERA"
        render = settings.operator(
            "take_system.open_take_settings",
            text="",
            icon="PREFERENCES",
            depress=engine.take_has_render_settings(scene, item),
        )
        render.take_uuid = item.uuid
        render.settings_kind = "RENDER"
        row.prop(
            item,
            "include_in_render",
            text="",
            icon=(
                "RESTRICT_RENDER_OFF"
                if item.include_in_render
                else "RESTRICT_RENDER_ON"
            ),
            toggle=True,
        )


class TS_PT_take_master_render(bpy.types.Panel):
    """Inherited render baseline stored on the Main take."""

    bl_idname = "SCENE_PT_take_master_render"
    bl_label = "Master Render Settings"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "scene"
    bl_order = 89

    @classmethod
    def poll(cls, context):
        scene = getattr(context, "scene", None)
        return (
            scene is not None
            and hasattr(scene, "take_system")
            and bool(scene.take_system.takes)
        )

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        state = scene.take_system
        main = engine.find_take(scene, state.main_take_uuid)
        if main is None:
            layout.label(text="Main take is missing.", icon="ERROR")
            layout.operator("take_system.initialize", icon="FILE_REFRESH")
            return

        layout.label(
            text="Main is inherited by every take.",
            icon="HOME",
        )
        try:
            overview = _render_profile_overview(scene, main)
            _draw_render_profile_overview(layout, overview)
            output = str(overview["filepath"] or "//")
            output_box = layout.box()
            output_box.label(text="Output Location", icon="FILE_FOLDER")
            output_box.label(text=f"Base Scene Output: {output}")
            output_box.label(
                text="Blank take outputs get unique filenames here.",
                icon="INFO",
            )
        except (
            engine.TakeSystemError,
            AttributeError,
            ReferenceError,
        ) as exc:
            layout.label(text=f"Master profile error: {exc}", icon="ERROR")

        is_applied = state.active_take_uuid == main.uuid
        if is_applied:
            edit = layout.operator(
                "take_system.edit_render_profile",
                text="Edit Master Render Settings...",
                icon="OUTPUT",
            )
            edit.take_uuid = main.uuid
        else:
            applied = engine.find_take(scene, state.active_take_uuid)
            layout.label(
                text=(
                    "Applied: "
                    f"{applied.name if applied is not None else '<missing>'}"
                ),
                icon="PLAY",
            )
            layout.label(
                text="Apply Main to edit the inherited baseline.",
                icon="INFO",
            )
            actions = layout.row(align=True)
            apply_main = actions.operator(
                "take_system.apply_take",
                text="Apply Main",
                icon="PLAY",
            )
            apply_main.take_uuid = main.uuid
            edit_slot = actions.row(align=True)
            edit_slot.enabled = False
            edit_slot.operator(
                "take_system.edit_render_profile",
                text="Edit Settings...",
                icon="OUTPUT",
            )


class TS_UL_overrides(bpy.types.UIList):
    """Direct override records for the selected take."""

    bl_idname = "TS_UL_overrides"

    def draw_item(
        self,
        context,
        layout,
        data,
        item,
        icon,
        active_data,
        active_propname,
        index=0,
        flt_flag=0,
    ):
        del icon, active_data, active_propname, index, flt_flag
        target_text, missing = _override_target_text(item)
        row = layout.row(align=True)
        row.label(
            text=target_text,
            icon="ERROR" if missing else "OBJECT_DATA",
        )
        row.label(text=item.data_path or "<missing path>", icon="RNA")
        row.label(text=_override_value_text(item))
        remove_operator = row.operator(
            "take_system.remove_override",
            text="",
            icon="X",
            emboss=False,
        )
        remove_operator.take_uuid = data.uuid
        remove_operator.override_uuid = item.uuid


class TS_PT_take_manager(bpy.types.Panel):
    """Main Take Manager panel in the dockable Properties editor."""

    bl_idname = "SCENE_PT_take_manager"
    bl_label = "Take Manager"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "scene"
    bl_order = 90

    @classmethod
    def poll(cls, context):
        scene = getattr(context, "scene", None)
        return scene is not None and hasattr(scene, "take_system")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        state = scene.take_system

        if not state.takes:
            layout.label(text="This scene has no Main take.", icon="INFO")
            layout.operator("take_system.initialize", icon="FILE_REFRESH")
            return

        selected = engine.selected_take(scene)
        applied = engine.find_take(scene, state.active_take_uuid)
        status = layout.box()
        status.label(
            text=(
                f"Applied: {applied.name}"
                if applied is not None
                else "Applied: <missing>"
            ),
            icon="PLAY",
        )
        if selected is not None and (
            applied is None or selected.uuid != applied.uuid
        ):
            status.label(
                text=f"Selected: {selected.name} (not applied)",
                icon="RESTRICT_SELECT_OFF",
            )
            status.label(
                text="Selecting does not apply a take.",
                icon="INFO",
            )

        layout.template_list(
            "TS_UL_takes",
            "",
            state,
            "takes",
            state,
            "active_take_index",
            rows=6,
        )

        add_take = layout.operator(
            "take_system.add_take",
            text="Add Take",
            icon="ADD",
        )
        add_take.parent_mode = "SELECTED"

        editable = selected is not None and not selected.is_main
        edit_row = layout.row(align=True)
        edit_row.enabled = editable
        duplicate_operator = edit_row.operator(
            "take_system.duplicate_take",
            text="Duplicate",
            icon="DUPLICATE",
        )
        delete_operator = edit_row.operator(
            "take_system.delete_take",
            text="Delete",
            icon="TRASH",
        )
        reparent_operator = edit_row.operator(
            "take_system.reparent_take",
            text="Reparent",
            icon="LINKED",
        )
        if selected is not None:
            duplicate_operator.take_uuid = selected.uuid
            delete_operator.take_uuid = selected.uuid
            reparent_operator.take_uuid = selected.uuid

        # Unchecking every group in the render dialog leaves the take's
        # batch-output override in place, so this remains a distinct action.
        inherit_row = layout.row(align=True)
        inherit_row.enabled = editable and engine.take_has_render_settings(
            scene,
            selected,
        )
        inherit_render = inherit_row.operator(
            "take_system.clear_render_settings",
            text="Inherit All Render Groups",
            icon="X",
        )
        if selected is not None:
            inherit_render.take_uuid = selected.uuid
            direct_groups = engine.direct_render_profile_groups(
                scene,
                selected,
            )
            if direct_groups and not selected.is_main:
                layout.label(
                    text="Direct groups: "
                    + ", ".join(
                        engine.RENDER_PROFILE_GROUP_LABELS[group_identifier]
                        for group_identifier in engine.RENDER_PROFILE_GROUPS
                        if group_identifier in direct_groups
                    ),
                    icon="DECORATE_KEYFRAME",
                )

        _draw_capture_controls(layout, scene, selected)


class TS_PT_take_batch_render(bpy.types.Panel):
    """Read-only queue preview and deliberate synchronous render actions."""

    bl_idname = "SCENE_PT_take_batch_render"
    bl_label = "Render Queue"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "scene"
    bl_order = 91
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        scene = getattr(context, "scene", None)
        return (
            scene is not None
            and hasattr(scene, "take_system")
            and bool(scene.take_system.takes)
        )

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        takes = scene.take_system.takes
        is_narrow = getattr(context.region, "width", 0) < 420
        try:
            plan = engine.build_batch_plan(scene)
        except (
            engine.TakeSystemError,
            AttributeError,
            ReferenceError,
            TypeError,
            ValueError,
        ) as exc:
            layout.label(text=f"Queue error: {exc}", icon="ERROR")
            return

        layout.label(
            text=f"Queue: {plan.queued} of {len(takes)} takes",
            icon="RENDER_STILL",
        )
        bulk = layout.row(align=True)
        include_all = bulk.operator(
            "take_system.set_batch_inclusion",
            text="Include All",
        )
        include_all.mode = "ALL"
        include_none = bulk.operator(
            "take_system.set_batch_inclusion",
            text="Include None",
        )
        include_none.mode = "NONE"

        for item in plan.items:
            take = engine.find_take(scene, item.take_uuid)
            if take is None:
                continue
            box = layout.box()
            header = box.row(align=True)
            header.prop(take, "include_in_render", text="")
            header.label(
                text=f"{'    ' * item.depth}{item.take_name}",
                icon=(
                    "ERROR"
                    if item.included and item.errors
                    else "CHECKMARK"
                    if item.ready
                    else "CHECKBOX_DEHLT"
                ),
            )
            header.label(
                text=(
                    "Needs attention"
                    if item.included and item.errors
                    else "Ready"
                    if item.ready
                    else "Excluded"
                ),
            )

            summary = box.row(align=True)
            filename = (
                os.path.basename(item.file_path)
                if item.file_path
                else "<unresolved>"
            )
            if is_narrow:
                summary.label(
                    text=f"{item.camera_name or '<no camera>'} | {filename}",
                    icon="CAMERA_DATA",
                )
            else:
                summary.label(
                    text=(
                        f"{item.camera_name or '<no camera>'} | "
                        f"{item.file_format or '<format>'} "
                        f"{item.resolution_x} x {item.resolution_y} "
                        f"@ {item.resolution_percentage}% | {filename}"
                    ),
                    icon="CAMERA_DATA",
                )
            for issue in item.issues:
                issue_row = box.row()
                issue_row.alert = (
                    item.included and issue.severity == "ERROR"
                )
                issue_row.label(
                    text=issue.message,
                    icon=(
                        "ERROR"
                        if issue.severity == "ERROR"
                        else "INFO"
                    ),
                )

        selected = engine.selected_take(scene)
        selected_item = next(
            (
                item
                for item in plan.items
                if selected is not None and item.take_uuid == selected.uuid
            ),
            None,
        )
        if selected is not None and selected_item is not None:
            details = layout.box()
            details.label(
                text=f"Selected Destination: {selected.name}",
                icon="FILE_FOLDER",
            )
            if is_narrow:
                details.label(text="Output Override")
                details.prop(selected, "render_output_path", text="")
            else:
                details.prop(
                    selected,
                    "render_output_path",
                    text="Output Override",
                )
            if selected_item.file_path:
                folder, filename = os.path.split(selected_item.file_path)
                details.label(text=f"File: {filename}", icon="IMAGE_DATA")
                if folder:
                    details.label(text=f"Folder: {folder}")
            else:
                details.label(text="File: <unresolved>", icon="ERROR")

        actions = layout.column(align=True)
        actions_enabled = plan.can_render
        preflight_row = actions.row()
        preflight_row.enabled = actions_enabled
        preflight_label = f"Preflight {plan.queued} Take"
        if plan.queued != 1:
            preflight_label += "s"
        preflight_row.operator(
            "take_system.preflight_batch",
            text=preflight_label,
            icon="CHECKMARK",
        )
        render_row = actions.row()
        render_row.enabled = actions_enabled
        render_row.scale_y = 1.4
        render_label = f"Review & Render {plan.queued} Take"
        if plan.queued != 1:
            render_label += "s"
        render_label += "..."
        render_row.operator(
            "take_system.render_included_takes",
            text=render_label,
            icon="RENDER_STILL",
        )
        if not plan.queued:
            layout.label(
                text="Include at least one take to build the queue.",
                icon="INFO",
            )
        elif plan.errors:
            layout.label(
                text=(
                    f"Resolve {len(plan.errors)} queue error(s) before "
                    "preflight or rendering."
                ),
                icon="ERROR",
            )
        else:
            layout.label(
                text="Preflight writes no files.",
                icon="INFO",
            )
            layout.label(
                text="Rendering runs synchronously.",
                icon="INFO",
            )

        report = engine.last_batch_report(scene)
        if report is not None:
            result = layout.box()
            result.label(text="Last Batch Result", icon="INFO")
            if isinstance(report, engine.BatchPreflightReport):
                if report.ok:
                    result.label(
                        text=(
                            f"Preflight passed for {report.queued} take(s); "
                            "scene restored."
                        ),
                        icon="CHECKMARK",
                    )
                else:
                    error_row = result.row()
                    error_row.alert = True
                    error_row.label(
                        text=f"Preflight failed: {report.error}",
                        icon="ERROR",
                    )
                    if report.restored:
                        result.label(
                            text="Live scene state restored.",
                            icon="FILE_REFRESH",
                        )
            elif isinstance(report, engine.BatchRenderReport):
                if report.ok:
                    result.label(
                        text=(
                            f"Rendered {len(report.rendered)} of "
                            f"{report.queued}; scene restored."
                        ),
                        icon="CHECKMARK",
                    )
                else:
                    error_row = result.row()
                    error_row.alert = True
                    error_row.label(
                        text=(
                            f"Render stopped"
                            f"{f' at {report.failed_take_name}' if report.failed_take_name else ''}: "
                            f"{report.error or 'Unknown error'}"
                        ),
                        icon="ERROR",
                    )
                if report.rendered:
                    result.label(
                        text=f"Files written: {len(report.rendered)}",
                        icon="FILE_FOLDER",
                    )
                    plan_by_uuid = {
                        item.take_uuid: item
                        for item in (
                            report.plan.items
                            if report.plan is not None
                            else ()
                        )
                    }
                    for rendered in report.rendered[:3]:
                        planned = plan_by_uuid.get(rendered.take_uuid)
                        result.label(
                            text=(
                                planned.file_path
                                if planned is not None
                                else rendered.output_path
                            ),
                        )
                    if len(report.rendered) > 3:
                        result.label(
                            text=f"...and {len(report.rendered) - 3} more",
                        )
                if report.restored and not report.ok:
                    result.label(
                        text="Live scene state restored.",
                        icon="FILE_REFRESH",
                    )
            if getattr(report, "restoration_issues", None):
                restoration_row = result.row()
                restoration_row.alert = True
                restoration_row.label(
                    text="Scene restoration needs attention.",
                    icon="ERROR",
                )


class TS_PT_take_overrides(bpy.types.Panel):
    """Inspector for the selected take's direct override records."""

    bl_idname = "SCENE_PT_take_overrides"
    bl_label = "Selected Take Overrides"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "scene"
    bl_order = 92
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        scene = getattr(context, "scene", None)
        return (
            scene is not None
            and hasattr(scene, "take_system")
            and engine.selected_take(scene) is not None
        )

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        state = scene.take_system
        selected = engine.selected_take(scene)
        if selected is None:
            layout.label(text="No take selected", icon="INFO")
            return

        if selected.overrides:
            layout.template_list(
                "TS_UL_overrides",
                "",
                selected,
                "overrides",
                state,
                "active_override_index",
                rows=5,
            )
        else:
            layout.label(
                text=f"'{selected.name}' has no direct overrides.",
                icon="INFO",
            )

        capture_column = layout.column()
        capture_column.enabled = selected.uuid == state.active_take_uuid
        capture_column.operator(
            "take_system.capture_path_override",
            text="Capture by RNA Path",
            icon="DECORATE_KEYFRAME",
        )
        if selected.uuid != state.active_take_uuid:
            layout.label(
                text="Apply this take before capturing live property values.",
                icon="INFO",
            )
        else:
            layout.label(
                text="Tip: right-click most property controls to capture them.",
                icon="QUESTION",
            )


CLASSES = (
    TS_UL_takes,
    TS_UL_overrides,
    TS_PT_take_master_render,
    TS_PT_take_manager,
    TS_PT_take_batch_render,
    TS_PT_take_overrides,
)
