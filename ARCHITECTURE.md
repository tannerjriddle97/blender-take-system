# Architecture

This is the current maintainer model for Blender Take System v0.7.0. It
describes boundaries and invariants, not every helper. Read `AI_CONTEXT.md` for
the latest compact state and decision log.

## System boundary

The add-on stores variants inside one Blender Scene. It does not duplicate the
Scene, Objects, Materials, or Collections to represent takes. Persistent data
lives in Blender `PropertyGroup` collections attached to the Scene. Runtime
trackers, caches, write guards, and result summaries are reconstructed after
load and are never alternate persistence.

```text
Blender RNA/datablocks
        ^ reads/writes
engine.py <---- recent.py <---- recording.py
    ^               ^               ^
    | semantic APIs | snapshots     | lifecycle/timers/msgbus
operators.py -----------------------+
    ^ undo/context/dialog/render callback
ui.py  [read-only draw + operator dispatch]
    ^
Properties > Scene
```

Dependencies point toward `engine.py`; the engine has no UI dependency.
`recent.py` discovers supported changes but delegates persistent commits to the
engine. `recording.py` owns observation lifecycle but does not invent a second
capture format. Operators translate Blender context into engine calls. UI code
shows state and invokes operators.

## Persistent model

`Scene.take_system` (`TS_PG_TakeSystem`) owns:

- a collection of `TS_PG_Take` records;
- selected and applied take UUIDs;
- selected override index;
- schema version and persistent batch configuration.

Each take has a stable UUID, display name, parent UUID, Main marker, direct
override collection, camera convenience metadata, and batch inclusion/output
metadata. Each override identifies its owner datablock plus RNA-relative path,
stores an exact typed value, and has its own stable UUID.

Schema version is `2`. Camera and inherited render profiles are ordinary
override records. Runtime recording state and derived batch plans are not
persistent.

## Identity and hierarchy

Blender `CollectionProperty` growth/removal can invalidate Python wrapper
references. Code that mutates take or override collections snapshots UUIDs and
re-resolves records afterward. Do not retain collection indexes or wrappers as
identity.

Hierarchy rules:

- exactly one Main root;
- Main has no parent;
- every non-Main take has one parent and resolves to Main;
- cycles, orphans, duplicate UUIDs, and illegal Main relationships fail
  validation;
- Add Take uses the highlighted take as parent;
- Duplicate recursively clones one complete subtree with fresh take/override
  UUIDs and remapped internal parent UUIDs;
- Delete removes one take and adopts its direct children into its parent;
- Reparent rejects cycles and illegal roots.

## Override key and resolution

One logical property is identified by its canonical owner and relative RNA
path. The engine canonicalizes embedded datablocks so stored targets remain
portable and auditable. Values are detached and encoded by exact type; pointer
and float edge cases must not be reduced to display strings.

Resolution walks Main to the requested leaf. For each logical key, the deepest
override replaces inherited records. Application is therefore deterministic
and independent of the previously applied branch.

## Capture

All capture modes converge on `engine.capture_change_batch()`:

```text
manual right-click/path ----+
recent action tracker ------+--> validate full change set --> seed missing Main --> atomic child commit
automatic recording --------+
```

The engine validates supported type, writable path, target identity, detached
value, current hierarchy, animation/driver restrictions, and baseline
availability before persistent writes. A child capture never replaces an
existing Main baseline. Partial change batches are not allowed.

Recent-action tracking is curated because Blender has no universal previous-
value diff. `recent.py` snapshots supported properties, groups actions over a
short quiet window, and maintains optimized LayerCollection occurrence caches.
Message bus notifications wake the tracker for common edits; depsgraph-backed
observation and guarded fallback remain authoritative.

Automatic recording is valid only for the applied non-Main take. Internal
writes are guarded. Apply, render, dialogs, take switches, undo/redo, load,
save, unregister, and failures commit/rebaseline/stop according to explicit
lifecycle rules.

## Apply transaction

`engine.apply_take()` performs:

1. hierarchy and complete resolved-value preflight;
2. target/path/type/writability validation;
3. dependency-safe ordering;
4. changed-only setters to avoid redundant RNA/depsgraph work;
5. a write journal containing concrete pre-write values;
6. rollback of all reversible writes on failure;
7. applied-state update only after success.

Rollback restores recorded values. It does not “apply the old take,” because
the pre-operation live Scene may intentionally differ from that take.

Selection is not application. Highlighting a row is read-only inspection.
Row camera/render settings that require a different take must ask for explicit
confirmation before applying it to the live Scene.

## Camera and render profiles

Camera is stored as the normal `Scene.camera` override and inherits through the
same resolution engine. UI convenience fields are not authoritative.

Render settings are divided into independently inherited groups: Engine &
Sampling, Resolution & Frame, Output & Format, Film Transparency, and Color
Management. The dialog stages native Blender controls. Apply commits enabled
groups atomically and removes disabled direct groups; Cancel restores the exact
pre-dialog live values. Engine-specific RNA is feature-detected.

Master Render Settings expose current/global baseline configuration separately
from per-take override decisions. This is information architecture, not a
second render-settings store.

## Batch planning and rendering

`engine.build_batch_plan()` is read-only. It derives hierarchy order,
inclusion, resolved camera, engine/format/resolution, final collision-safe
destination, readiness, and structured issues. It never applies takes or
writes Scene data.

Deep Preflight is explicit and transactional. `engine.render_take_batch()`
rebuilds/consumes the same authoritative semantics:

1. build the entire queue;
2. reject unsaved relative paths, missing/invalid cameras, unsupported still
   formats, and other queue-wide errors;
3. strictly dry-apply every queued take and restore;
4. finalize deterministic collision-safe paths;
5. apply and synchronously render each still;
6. restore concrete live values, render dependencies, camera/frame, selected
   and applied take, and selected override in `finally` handling;
7. report successes, failures, cancellation, and every irreversible file.

No UI draw path may invoke deep preflight. Files written by Blender are outside
undo and cannot be rolled back.

## Collection enabled state and performance

`LayerCollection.exclude` belongs to one View Layer occurrence, not globally
to a Collection. Identity uses stable View Layer/occurrence paths rather than
active UI context. Large-tree tracking uses direct cached readers, topology and
hierarchy signatures, dirty-ID reverse indexes, event-gated rebuilding, and
lazy initialization. Avoid unconditional depsgraph-wide path resolution.

## UI architecture

Panels are deliberately progressive:

- Master Render Settings: global baseline configuration/action.
- Take Manager: hierarchy, selected/applied disclosure, common actions,
  Inherit All Render Groups, and an inline Capture Changes box. Per-take
  camera and render settings open from the hierarchy row icons.
- Render Queue: collapsed planning, bulk inclusion, explicit preflight/review.
- Advanced Overrides: collapsed direct-record inspection/removal.

UI code may format derived information and dispatch operators. It must not
repair data, apply takes, capture properties, stage render settings, create
directories, or render during `draw()`.

## Registration, load, migration, and reload

`__init__.py` registers classes/properties/handlers and schedules safe Main
bootstrap outside restricted registration context. Load/migration repairs only
defined legacy representations. Unregister stops timers/message-bus handlers,
removes menus/handlers/properties, and supports module reload without retaining
old class objects.

Schema changes require:

1. a documented old-to-new interpretation;
2. idempotent migration;
3. fixtures covering old data;
4. save/reload verification;
5. packaged install/hot reload verification;
6. a schema increment only when persistent meaning actually changes.

## Extension seams

Prefer these paths:

- New supported property: add detached read/diff support in `recent.py` only if
  automatic/recent capture is desired; generic manual capture may already work.
- New take operation: implement semantics in `engine.py`, thin undoable
  operator in `operators.py`, presentation in `ui.py`, focused engine/operator/
  UI tests.
- New render group: feature-detect RNA, use generic overrides, define
  dependency order, test Main seeding/inheritance/Apply/Cancel/rollback.
- New batch diagnostic: derive in read-only plan, preserve plan/execution
  parity, add failure and no-mutation tests.
- New persistent field: justify why it cannot be derived or represented by
  generic overrides, then evaluate schema migration.

Avoid broad decomposition of `engine.py` or `recent.py` unless characterization
tests first freeze the affected behavior and the change has a concrete payoff.

## Known limits

- Blender cannot expose this Python add-on as a custom editor Space; it uses a
  Properties panel.
- Linked/read-only data may reject writes.
- Renamed/reordered path components can invalidate stored paths; never retarget
  silently.
- Animation/drivers may overwrite applied values during evaluation.
- Recent-action capture cannot support every Blender control.
- Root LayerCollection exclusion is unsupported.
- Batch rendering is still-image-only.
- Blender 5.0 is the declared floor and is executed in the test matrix.
- No license has been selected.
