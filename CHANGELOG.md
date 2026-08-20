# Changelog

This file summarizes user-visible releases. Internal rationale and validation
evidence are recorded compactly in `AI_CONTEXT.md`.

## [Unreleased]

- No approved product changes.

## [0.7.1] - 2026-08-20

### Fixed

- **Restored the Inherit All Render Groups button.** Two panels written for the
  v0.7.0 overhaul were never added to `ui.CLASSES` and so never registered,
  which silently removed this control. Unchecking every group in the render
  dialog is not equivalent — it leaves the take's batch-output override in
  place. The button now lives in Take Manager, with a line listing which
  groups are currently direct.
- Removed the two unregistered panels (~265 lines of dead UI) and corrected the
  documents that described them.
- Fixed a silent value-corruption path: a COLOR-subtype array with integer or
  boolean components was stored to the integer/boolean vectors but decoded from
  the unwritten float vector, so it round-tripped to zeros. No Blender RNA
  property currently has that shape, so the fault was latent.
- The declared Blender minimum is now `5.0.0`. The previous `4.0.0` claim could
  never have registered: `render_output_path` uses the
  `PATH_SUPPORTS_BLEND_RELATIVE` property option, which post-dates Blender 4.0.
- `bl_info` now names the actual author and links the repository.

### Performance

- Automatic recording no longer rewrites every take's `is_recording` flag on
  every timer tick. An idle six-take scene was performing 60 RNA writes per
  second; it now performs none.
- The take list resolves its hierarchy once per redraw instead of once per row,
  removing an O(takes squared) cost from panel drawing.
- The render-profile overview reads its six values from one resolution pass
  instead of six.
- Render-setting path membership and group lookup are now O(1).

### Internal

- `_CORE_RENDER_SETTING_PATHS` is derived from the grouped table instead of
  being a second hand-maintained copy of the same 22 paths.
- Removed four unreferenced functions and two dead parameters.
- Enum caches and the bootstrap warning set are cleared on file load and pruned
  with every other runtime cache.
- `recording` no longer reaches into a private `recent` name for scene identity.
- The release ZIP name and the install test's expected version are derived from
  `bl_info` rather than hardcoded in three places.

### Safety and compatibility

- Persistent schema remains version 2; existing data requires no migration.
- No change to persistence, inheritance, recording, apply, or render-transaction
  semantics. The strict-apply rollback mechanism was deliberately left as-is.
- Validated in Blender 5.0.1, 5.1.2, and 5.2.0.

## [0.7.0] - 2026-08-20

### Changed

- Added a separate Master Render Settings section for the inherited/global
  baseline.
- Reorganized the Properties UI around progressive disclosure: Take Manager,
  selected-take settings, Capture Changes, collapsed Render Queue, and advanced
  overrides.
- Replaced separate Top-Level and Child actions with one Add Take action. The
  new take becomes a child of the highlighted row; highlighting Main creates a
  top-level variant.
- Duplicate now copies the highlighted take and its entire descendant subtree.
- Added compact row camera and render-profile controls. Opening settings for a
  non-applied take requires explicit confirmation before changing live state.
- Consolidated automatic recording and recent-action capture in Take Manager.
- Replaced the opaque selected-take batch box with a hierarchy-ordered,
  read-only Render Queue showing resolved camera, destination, format,
  resolution, and readiness.
- Added explicit whole-queue Preflight and Review & Render confirmation.

### Safety and compatibility

- Persistent schema remains version 2; existing data requires no new
  migration.
- UI drawing and ordinary batch planning remain read-only.
- Render execution retains queue-wide preflight and exact scene/manager
  restoration after success or failure.
- Validated in Blender 5.2.0 LTS with 14 background regression lanes, isolated
  ZIP installation, four GUI scenarios, save/reload, injected failures, and a
  real still render.

## [0.6.2] - 2026-07-27

- Added Blender-native Cycles render-denoiser selection and Transparent Glass
  to inherited render profiles.

## [0.6.1] - 2026-07-27

- Added independently inherited render-profile groups and a transactional
  native settings dialog.

## [0.6.0] - 2026-07-27

- Added opt-in automatic recording with quiet-period action grouping, explicit
  Commit Pending, lifecycle guards, and fail-closed error behavior.

## [0.5.0]

- Added inherited camera/render settings and transactional still batch
  rendering on persistent schema 2.

## [0.4.2]

- Added optimized per-View-Layer `LayerCollection.exclude` tracking for large
  collection trees.

## [0.4.0]

- Added arbitrary Main-rooted take hierarchy and deepest-wins inheritance.

## [0.3.0]

- Added the dockable Properties > Scene Take Manager.

## [0.2.0]

- Added generic property override capture, resolution, and apply.

## [0.1.0]

- Added persistent Scene-local take data and Main bootstrap.

[0.7.0]: https://github.com/tannerjriddle97/blender-take-system/releases/tag/v0.7.0
[0.6.2]: https://github.com/tannerjriddle97/blender-take-system/releases/tag/v0.6.2
[0.6.1]: https://github.com/tannerjriddle97/blender-take-system/releases/tag/v0.6.1
[0.6.0]: https://github.com/tannerjriddle97/blender-take-system/releases/tag/v0.6.0
