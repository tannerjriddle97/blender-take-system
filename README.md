# Blender Take System

Blender Take System is an installable Blender add-on modeled on Cinema 4D's
Take Manager. It stores property overrides in a Main-rooted hierarchy so one
scene can hold material, transform, visibility, camera, and render-setting
variants without duplicating scene content.

- Current release: **0.7.0 (Take Manager workflow overhaul)**
- Persistent schema: **2**
- Supported Blender versions: **4.0+**
- Verified Blender versions: **5.1.2 and 5.2.0**

## Documentation

- [AI contributor contract](AGENTS.md)
- [Compact current context and decision log](AI_CONTEXT.md)
- [Architecture and invariants](ARCHITECTURE.md)
- [Contribution, test, and release procedure](CONTRIBUTING.md)
- [Release changelog](CHANGELOG.md)
- [User guide and API examples](blender_take_system/README.md)
- [Detailed engineering handoff](BLENDER_TAKE_SYSTEM_HANDOFF.md)
- [Completed v0.7 UI-overhaul rationale](UI_OVERHAUL_HANDOFF.md)
- [Original product specification](blender_take_system_addon_prompt.md)

New agents should read `AGENTS.md` and `AI_CONTEXT.md` first. The compact
context file is the canonical current-state summary; the longer handoffs retain
implementation history and deeper failure rationale.

## Repository layout

- `blender_take_system/` — installable add-on package
- `tests/` — Blender background integration and regression tests
- `examples/` — small example-scene scripts
- `AI_CONTEXT.md` — current state, recent decisions, risks, and validation
- `ARCHITECTURE.md` — module boundaries, invariants, and extension seams
- `BLENDER_TAKE_SYSTEM_HANDOFF.md` — detailed historical engineering rationale

## Build and test

Fast documentation/context integrity check:

```powershell
python .\tests\check_documentation.py
```

Run this Blender-independent check before pushes and pull requests.

From PowerShell:

```powershell
.\tests\run_take_system_tests.ps1
```

The runner selects the newest installed Blender unless `-BlenderPath` is
provided. It rebuilds and verifies the installable ZIP before running all test
lanes.

Build only:

```powershell
.\tests\build_take_system_package.ps1
```

The generated release archive is written to `dist/` and is intentionally not
tracked in Git. Release ZIPs should be attached to a GitHub Release.

## Roadmap

Phases 1–6 are complete. Phase 6 adds opt-in automatic recording for the
applied non-Main take. Supported edits are grouped into atomic override
batches, Main baselines are seeded automatically, and recording fails closed
on invalid or unsupported changes.

Version 0.6.1 added inherited per-take render profiles, and 0.6.2 added native
Cycles denoiser and Transparent Glass controls. Version 0.7.0 reorganizes the
workflow around Master Render Settings, one highlighted-parent **Add Take**
action, recursive branch duplication, row-level camera/render controls, a
read-only render queue with explicit preflight, and consolidated change capture.

Phase 7 is reserved for later exchange and workflow features such as JSON
import/export, ordering improvements, and opt-in take previews.

No open-source license has been selected yet.
