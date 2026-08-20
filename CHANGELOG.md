# Changelog

This file summarizes user-visible releases. Internal rationale and validation
evidence are recorded compactly in `AI_CONTEXT.md`.

## [Unreleased]

- No approved product changes.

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
