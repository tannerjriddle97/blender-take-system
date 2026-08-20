# Contributing

Start with `AGENTS.md` and `AI_CONTEXT.md`. Preserve the invariant contract in
`ARCHITECTURE.md`. This project is Blender-integration heavy; ordinary Python
syntax checks are not adequate validation.

## Environment

- Windows PowerShell scripts are the canonical runners.
- Blender 5.0+ is declared; Blender 5.0.1, 5.1.2, and 5.2.0 have been
  exercised.
- The runners select the newest Blender under
  `C:\Program Files\Blender Foundation` or accept `-BlenderPath`.
- Generated state lives under `.take_system_test/`; release ZIPs live under
  ignored `dist/`.

## Workflow

1. Create a focused branch from current `main`.
2. Inspect tests and the current workflow before changing code.
3. Add a characterization test first when existing behavior is uncertain.
4. Implement the smallest semantic change behind an engine seam; keep Blender
   context and UI translation in operators/UI.
5. Run focused tests while iterating.
6. Run the full required gates for the risk level below.
7. Prepend a dense record to `AI_CONTEXT.md` and update `CHANGELOG.md` for
   user-visible changes.
8. Check links, versions, schema statements, package names, and stale handoff
   claims before committing.

Fast documentation consistency check (does not import Blender):

```powershell
python .\tests\check_documentation.py
```

Run the same check before every push or pull request. CI is not currently
configured; Blender integration and documentation checks are locally produced
evidence.

## Test routing

| Change surface | Minimum focused coverage |
|---|---|
| Typed values, paths, capture, resolve | `take_system_core_test.py`, `take_system_apply_noop_test.py` |
| Take creation/duplicate/delete/reparent | `take_system_hierarchy_test.py`, `take_system_propertygroup_stability_test.py`, `take_system_operator_test.py` |
| UI labels/layout/availability | `take_system_ui_test.py`, relevant GUI cases |
| Camera/render configuration | `take_system_phase5_test.py`, `take_system_render_profile_test.py`, GUI settings case |
| Recent-action discovery | `take_system_recent_action_test.py`, `take_system_recent_perf_test.py` |
| Automatic recording/lifecycle | `take_system_recording_test.py`, recent-action tests |
| LayerCollection state/performance | `take_system_collection_state_test.py`, `take_system_recent_perf_test.py` |
| Batch plan/render/output/restore | `take_system_batch_render_test.py`, GUI review case |
| Persistence/schema/migration | `take_system_persistence_test.py`, packaged install |
| Registration/reload/package | `take_system_install_test.py` |

Individual background test example:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' `
  --background --factory-startup --python-exit-code 1 `
  --python .\tests\take_system_hierarchy_test.py
```

Full background/package suite:

```powershell
.\tests\run_take_system_tests.ps1
```

Full non-background GUI suite:

```powershell
.\tests\run_take_system_gui_tests.ps1
```

GUI cases cover wide and approximately 310-pixel Properties widths, render
review, and settings confirmation/dialog behavior.

## Risk gates

- Documentation-only, outside packaged `blender_take_system/`: run
  `tests/check_documentation.py` and `git diff --check`; do not rebuild an
  already published versioned ZIP.
- UI-only: UI background test plus wide/narrow GUI lanes; full suite before
  merge because draw imports engine/runtime state.
- Engine, model, recording, render, lifecycle, or package changes: full
  background and GUI suites.
- Persistent schema change: full suites plus explicit old-data migration,
  save/reload, hot reload, and isolated packaged-install evidence.
- Release: every gate plus independent ZIP entry/source hashing and remote
  branch/tag/release/asset verification.

## Release procedure

1. Choose a new version. Never overwrite an existing public version with new
   bytes.
2. Update `bl_info`, public documentation, package output path, install test,
   `CHANGELOG.md`, and `AI_CONTEXT.md` together.
3. Run both full runners in the declared verification Blender version.
4. Confirm the install test imported the built ZIP rather than workspace
   source.
5. Verify the archive contains only the intended add-on files and hash each
   entry against source.
6. Record ZIP filename, size, SHA-256, test version, and results.
7. Commit and tag the exact tested source.
8. Push the feature/release branch and fast-forward `main` only when ancestry
   permits.
9. Publish the exact verified ZIP as a GitHub Release asset.
10. Verify remote branch commit IDs, tag target, latest release, asset size,
    and GitHub-reported digest.

Tests on a development branch must not silently replace the canonical asset of
an already published version. Use a branch-specific output path or intentionally
bump the version when distributable source changes.

## Live Blender safety

Passing isolated tests does not authorize edits to a user's open `.blend`.
Before an authorized live install/reload, capture add-on version, schema, take
and override counts, hierarchy identities, selected/applied IDs, and a logical
scene fingerprint. Recompare after activation. Do not save unless explicitly
requested. Prefer Blender-aware programmatic inspection; UI drawing and preview
must remain read-only.

## Documentation discipline

- `AI_CONTEXT.md` is current-state truth and the reverse-chronological decision
  delta.
- `ARCHITECTURE.md` changes only when boundaries, invariants, or extension seams
  change.
- `CHANGELOG.md` describes user-visible releases.
- Long handoffs preserve historical rationale but must begin with an explicit
  current/superseded status.
- Tests are executable specifications. Update prose and tests in the same
  change when semantics move.

## Pull requests

Use `.github/pull_request_template.md`. Keep unrelated changes out of the
branch. State which invariants were at risk, what was run in Blender, and
whether persistent data, live Scene state, render output, or the release asset
can change.
