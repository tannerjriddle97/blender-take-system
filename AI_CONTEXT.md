# AI_CONTEXT

Purpose: canonical low-token project state for agents. Optimize this file for
precision and updateability, not narrative readability. Read `AGENTS.md` first.
Long-form evidence lives in `ARCHITECTURE.md`,
`BLENDER_TAKE_SYSTEM_HANDOFF.md`, and tests.

## UPDATE_PROTOCOL

`CURRENT_STATE`, `OPEN_WORK`, and `RISKS` must describe HEAD. Prepend meaningful
work to `RECENT_CHANGE_LOG`; never rewrite the reason behind an old decision
unless correcting a factual error. Record format:

`date | commit/tag | surface | what | why | design/constraint | semantics | validation | residual`

Use exact identifiers, test filenames, version/schema numbers, and hashes when
available. One dense paragraph per change is preferred over conversational
history. User-visible changes also update `CHANGELOG.md`.

## CURRENT_STATE

```text
project=Blender Take System
repo=https://github.com/tannerjriddle97/blender-take-system
release=v0.7.1
release_commit=55a7c7f
addon_version=(0,7,1)
persistent_schema=2
declared_blender=5.0+
verified_blender=5.0.1,5.1.2,5.2.0
release_asset=blender_take_system_v0_7_1.zip
release_sha256=CEAA168E52DD98C8CEE5DEADCA42A005315AD675864919A7B48895BCBA87D8AC
release_bytes=83858
ui_location=Properties>Scene
phase=1-6 complete; v0.7 UI overhaul complete; v0.7.1 audit cleanup complete; Phase 7 deferred
license=none selected
```

Product model: one Blender Scene owns Main plus an arbitrary child hierarchy.
A take stores typed property overrides instead of scene copies. Applying a take
resolves Main-to-leaf and writes deepest-wins values. Selected row is inspection
state; applied take is live-scene state. Recording/capture writes only to the
applied non-Main take. Still render batches are planned read-only, preflighted
as a whole, executed transactionally, and restored to exact pre-write state.

Current UI IA:

```text
Master Render Settings [global/current baseline; deliberate edit action]
Take Manager
  applied-state disclosure
  hierarchy rows [apply radio | name | override count | camera | render gear | queue]
  Add Take [child of highlighted row; Main=>top-level]
  Duplicate [highlighted take + complete descendant subtree]
  Delete | Reparent
  Inherit All Render Groups [clears direct render records + batch output]
  Capture Changes [recording + recent-action capture; inline box]
Render Queue [collapsed; hierarchy ordered; read-only plan; explicit preflight/review/render]
Advanced Overrides [collapsed]
```

## SOURCE_MAP

```text
blender_take_system/model.py      persistent PropertyGroups only
blender_take_system/engine.py     hierarchy; UUIDs; paths; typed values; capture; resolve/apply; render profiles; batch plan/transaction
blender_take_system/recent.py     runtime supported-property snapshots/diffs; action grouping; collection performance indexes
blender_take_system/recording.py  eligibility; msgbus wakeups; timers; lifecycle; fail-closed status
blender_take_system/operators.py  undoable/contextual actions; settings dialogs; render callback
blender_take_system/ui.py         read-only layout/lists/panels; no semantic ownership
blender_take_system/__init__.py   metadata; registration; handlers; migration/bootstrap; reload teardown
tests/                            Blender integration/regression truth
blender_take_system/README.md     current user workflow/API examples
ARCHITECTURE.md                   maintainer model and change seams
BLENDER_TAKE_SYSTEM_HANDOFF.md    deep history/failure rationale
UI_OVERHAUL_HANDOFF.md            v0.7 design brief + completion record
```

High-value engine seams:

```text
ensure_main_take(scene)
create_take(scene,name,parent_uuid,make_active)
duplicate_take(scene,take_uuid,make_active)          # recursive subtree
reparent_take(scene,take_uuid,parent_uuid)
delete_take(scene,take_uuid)                         # children adopted by parent
capture_change_batch(scene,changes,take_uuid)
configure_render_profile(...); restore_render_profile(...)
apply_take(scene,take_uuid,...)
build_batch_plan(scene,take_uuids=None)              # read-only
render_take_batch(scene,render_callback,take_uuids=None)
```

## CONSERVATION_LAWS

```text
identity: UUID, never CollectionProperty index/reference across mutation
root: exactly one Main; Main has no parent; all other takes resolve to Main
resolution: logical-key dedupe; Main->leaf; deepest wins
storage: exact typed detached values; owner ID + RNA-relative path; pointer refs remain auditable
capture: supported+writable+validated entire batch; missing Main seeded; one atomic commit
apply: strict preflight; dependency order; changed-only setters; reversible journal
selection!=application: highlight must not write scene; settings action may apply only after explicit confirmation
recording: applied non-Main only; internal-write guard; quiet-group commit; fail closed
UI/preview: draw and lightweight plan are pure reads
render: whole-queue validation before file writes; deterministic names; concrete-value restoration; written files reported
migration: schema changes explicit, versioned, tested through save/reload and packaged install
release: published ZIP immutable; archived entry hashes equal tagged source
```

## TEST_GATES

```text
background_all=tests/run_take_system_tests.ps1
gui_all=tests/run_take_system_gui_tests.ps1
package=tests/build_take_system_package.ps1
background_count=14 + isolated packaged install
gui_cases=wide,narrow,review,settings
last_full_result=2026-08-20 Blender 5.2.0 LTS PASS and Blender 5.0.1 PASS (declared floor is executed)
last_evidence=real 8x8 PNG render; save/reload; rollback injection; isolated ZIP install; wide/narrow draw; review/settings dialogs; v0.7.1 added declared-vs-registered UI guard, idle-tick write count, one-resolve-per-redraw, COLOR component round-trip, derived render-path table
```

Feature-to-test routing is in `CONTRIBUTING.md`. Release validation must run
both runners and independently compare ZIP entry SHA-256 values with source.

## RECENT_CHANGE_LOG

2026-08-20 | v0.7.1-audit-cleanup | audit cleanup release | deleted `TS_PT_take_scene_settings`/`TS_PT_take_capture_changes` (~265 lines declared but absent from `ui.CLASSES`, so never registered since v0.7.0), restored the Inherit All Render Groups button into Take Manager, fixed COLOR+INT/BOOL decode, derived `_CORE_RENDER_SETTING_PATHS` from the group table, made render-path membership/group lookup O(1), stopped the recording timer rewriting `is_recording` every tick, cut take-list hierarchy resolution from once-per-row to once-per-redraw, cut render-overview resolves 6->1, removed 4 dead functions + 2 dead params, cleared enum caches on load, promoted `recent.scene_uid`, moved `bl_info` to author/doc_url/(5,0,0), derived the ZIP name from `bl_info` | the v0.7.0 overhaul reused `bl_order` 91/92 and orphaned two panels, which silently deleted a documented control and left six documents describing a UI that does not ship; the same audit found measurable idle cost and a latent silent-corruption path | UI drawing stays read-only and the deleted panels' remaining reachable content already lived on the hierarchy rows and in `_draw_capture_controls`; `is_render_setting_path` became a frozenset and `render_setting_group_for_path` a dict, both built at import with the previous precedence; core path ordering preserved because `_mandatory_batch_snapshots` restores engine->format->colour-depth in capture order | persistent schema stays 2 with no migration; no change to persistence, inheritance, recording, apply, or render-transaction semantics; the strict-apply rollback was reverted to its original `write_path_value` form after `take_system_apply_noop_test` showed the mechanism is pinned deliberately and no failure mode justified changing it | full suite PASS on Blender 5.2.0 and 5.0.1; measured idle `is_recording` writes 60/s->0, hierarchy rebuilds per redraw N+1->1, render-overview resolves 6->1; new guards in `check_documentation.py` (AST: every declared UI class must be in `ui.CLASSES`), `take_system_ui_test.py`, `take_system_recording_test.py`, `take_system_core_test.py`, `take_system_render_profile_test.py` | `resolved_scene_value` is now unused internally but retained as documented scripting API; four operators (`apply_active_take`, `apply_selected_take`, `clear_take_camera`, `capture_render_settings`) remain F3-only by choice; released as v0.7.1; ZIP is 83,858 bytes with all 8 entries hash-verified against source; the archive embeds timestamps so it is not byte-reproducible, meaning the recorded SHA-256 is that of the uploaded asset and a local rebuild will differ

2026-08-20 | docs/ai-handoff | contributor context | added `AGENTS.md`, canonical `AI_CONTEXT.md`, `ARCHITECTURE.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, PR checklist, and Blender-independent documentation checker; updated both handoffs from prospective v0.6.2 guidance to v0.7.0 completion state | prevent cold-start agents from reimplementing completed UI work and encode mandatory invariants/test/release behavior | compact current truth is canonical; long handoffs remain historical depth; checker enforces required files, source-aligned version/schema, completion markers, relative links, and removal of obsolete repo path; future changes must prepend one record here | documentation/tooling only; no add-on/schema/artifact semantics | `tests/check_documentation.py`, link/version/consistency checks | no CI is configured because the available GitHub OAuth credential lacks workflow scope; Blender integration and doc checks run locally; context quality still depends on recording decision rationale, not just passing structural checks

2026-08-20 | 9f39e44/v0.7.0 | release | bumped add-on/package/docs from 0.6.2 to 0.7.0 and published verified GitHub asset | UI overhaul was a coherent workflow change and old v0.6.2 ZIP was stale relative to source, so overwriting it would destroy artifact identity | persistent schema intentionally stayed 2 because UI and runtime helper changes added no incompatible stored representation | no migration; existing 0.4.x-0.6.x data upgrades in place | 14 background lanes + packaged install + 4 GUI cases PASS in Blender 5.2; ZIP 82,769 bytes; SHA-256 above; public main/ui-overhaul/tag/release verified | Blender 4.x still not executed

2026-08-20 | d6e7f7a | Take Manager hierarchy workflow | replaced Top-Level/Child actions with one Add Take under highlighted row; Main highlight creates top-level; duplicate now clones complete descendant subtree; removed redundant Reapply/Edit Selected Render Settings buttons; row camera/gear controls open settings with explicit apply confirmation; capture moved into manager | reduce choice overload, distinguish hierarchy selection from live application, and expose per-take configuration at point of use | engine subtree clone assigns fresh take/override UUIDs and reconstructs internal parent links; settings cannot silently alter live scene | stored take meaning unchanged; duplicate behavior deliberately expanded from node to branch | hierarchy, PropertyGroup stability, phase5, recent/recording, UI, install, GUI settings tests PASS | delete still adopts children rather than deleting subtree; this asymmetry is intentional existing behavior

2026-08-20 | 45e23d4 | information architecture | introduced Master Render Settings; reorganized manager into progressive sections; compact row controls; consolidated recording/recent capture; renamed batch area Render Queue | show global configuration before take-specific overrides; keep common hierarchy operations visible and advanced detail collapsed | UI composition only; operators/engine remain semantic owners; draw stays read-only | no schema or inheritance change | GUI wide/narrow + UI/install/recent/recording tests PASS | Blender native panel density remains width-dependent

2026-08-20 | 2c51c17 | batch workflow | added hierarchy-ordered read-only `build_batch_plan`, per-take readiness/destination/camera/format/resolution display, Include All/None, explicit preflight, review/confirm render, runtime last-result reporting, and GUI scenarios | old selected-take batch box hid queue consequences and output destinations | ordinary plan never applies takes; deep preflight is explicit; execution consumes/rebuilds authoritative plan; transaction/restoration seam preserved | persistent inclusion/output fields unchanged; schema stays 2 | batch plan/order/collisions/errors/plan-execution parity/no-mutation/partial failure/real render + GUI review PASS | output files remain irreversible external effects

2026-07-27 | 701e6a2/v0.6.2 | render profile | native Cycles denoiser selector and Transparent Glass added to inherited render-profile groups | match Blender-native render configuration without duplicating custom enums | feature-detect engine/version RNA; same generic override engine | schema unchanged | render-profile lanes Blender 5.1.2/5.2 PASS | future Blender RNA changes require feature detection

2026-07-27 | 9b808fd/v0.6.1 | render profile | added independently inherited render groups and transactional native settings dialog | whole-profile snapshots overrode unrelated child choices; groups enable progressive inheritance | Main baseline protected; Apply atomic; Cancel restores staged live values | schema unchanged; ordinary override records authoritative | render-profile rollback/inheritance tests PASS | not every engine-specific property is captured

2026-07-27 | 13539c5/v0.6.0 | recording | added opt-in automatic recording over recent-action tracker with 0.45s grouping and Commit Pending | reduce repetitive manual capture while preventing programmatic self-recording | reuse supported-property discovery and `capture_change_batch`; msgbus hint + depsgraph authority; lifecycle fail-close | committed results are ordinary overrides; runtime tracker/status not persistent | recording/recent/performance/GUI lifecycle tests PASS | Blender timer commits cannot create an independent named undo step

## OPEN_WORK

```text
P7_DEFERRED=json import/export with reconciliation diagnostics
P7_DEFERRED=operator ordering; drag/drop only if Blender API proves robust
P7_DEFERRED=opt-in cached previews/thumbnails; no hidden render-on-depsgraph
DOC=add formal public API stability policy only if external scripting consumers emerge
LICENSE=user decision required before adding any license
```

No feature in `OPEN_WORK` is approved merely because it is listed. Confirm
scope with the user before implementation.

## RISKS

```text
R1 engine.py/recent.py are large; prefer narrow seams and characterization tests over broad rewrite
R2 Blender names/indexes in RNA paths can become invalid after rename/reorder; fail visibly, never retarget silently
R3 animated/driven evaluation can overwrite applied values
R4 linked/read-only datablocks can reject writes
R5 message bus is incomplete; depsgraph + guarded fallback remain authoritative
R6 LayerCollection identity is per occurrence and context-sensitive; use cached occurrence paths/indexes
R7 render files cannot be rolled back; restoration covers Blender/live state only
R8 no CI currently launches Blender; green status is locally produced evidence
R9 bl_info floor must stay executable; PATH_SUPPORTS_BLEND_RELATIVE made the old 4.0 claim unregisterable
R10 no license selected
```
