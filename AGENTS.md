# AI contributor contract

This repository is designed to be continued by an AI agent without access to
the conversation that produced it. Read these files before changing code:

1. `AI_CONTEXT.md` — compact current truth, recent decisions, risks, and gates.
2. `ARCHITECTURE.md` — boundaries, data flow, invariants, and extension seams.
3. The tests closest to the requested change.
4. `blender_take_system/README.md` for user-visible behavior.
5. `BLENDER_TAKE_SYSTEM_HANDOFF.md` only when deeper historical reasoning is
   needed.

When documents disagree, use this precedence order:

1. explicit current user request;
2. executable tests and persistent schema behavior;
3. current source code;
4. `AI_CONTEXT.md` and `ARCHITECTURE.md`;
5. long-form historical handoffs and the original product prompt.

Do not infer a semantic change from a UI request. Surface rearrangement must
not alter persistence, inheritance, recording, application, rendering,
transaction, or scene-safety behavior unless the request explicitly requires
that change and new tests define it.

## Required invariants

- Main is the unique hierarchy root.
- Takes and overrides use UUID identity; re-resolve objects after any Blender
  `CollectionProperty` mutation.
- Selection is inspection state. Application writes resolved values to the
  live scene. Never collapse these concepts.
- Override resolution is Main-to-leaf; the deepest record for one logical
  property wins.
- The generic override table is authoritative. Camera and render-profile UI
  metadata must not become a second persistence system.
- Capture must seed a missing Main baseline, validate the complete batch, and
  commit atomically.
- Apply must preflight strictly, write only changed values, and roll back all
  reversible writes on failure.
- UI `draw()` and ordinary previews/plans are read-only.
- Automatic recording is opt-in, targets only the applied non-Main take, and
  must stop or reconcile around internal writes, undo/redo, load, save, and
  failures.
- Batch rendering plans and preflights the whole queue before output, uses
  deterministic collision-safe paths, and restores concrete pre-write scene
  values and manager identity in `finally` paths.
- Files already written are irreversible and must be reported honestly.
- Existing schema-2 `.blend` data must remain readable unless a deliberate,
  tested migration increments `SCHEMA_VERSION`.
- Never inspect UI by mutating a user's live scene. Fingerprint before any
  authorized live add-on activation or reload, compare afterward, and do not
  save the user's file.

## Change procedure

1. Inspect the workflow and relevant tests before editing.
2. State the smallest coherent change and identify affected invariants.
3. Keep framework/UI code outside the engine boundary where practical.
4. Add or update focused regression coverage with the implementation.
5. Run the narrowest relevant lane while iterating, then the required release
   gates from `CONTRIBUTING.md`.
6. Update `AI_CONTEXT.md` for every meaningful change. Prepend one compact
   record under `RECENT_CHANGE_LOG` using its documented field format.
7. Update `CHANGELOG.md` for user-visible behavior or compatibility changes.
8. Update architecture or workflow docs when a source-of-truth statement has
   changed. Do not append contradictory prose.
9. Never overwrite a previously published versioned ZIP with different bytes.
   A changed distributable requires a new version and release asset.
10. Run `python tests/check_documentation.py`; it is the minimum automated
    guard against context/version/link drift.

## Scope and hygiene

- Preserve unrelated and uncommitted user files.
- Avoid broad refactors while fixing a bounded defect.
- Do not add hidden scene writes, background renders, implicit take applies, or
  dependency-graph-wide scans from UI drawing.
- Treat Blender message bus events as wakeup hints, not universal change
  detection.
- Blender 4.x is declared support but is not currently an executed validation
  lane. Feature-detect version-sensitive RNA and report that uncertainty.
- No open-source license has been selected. Do not invent one.

## Definition of done

A change is not complete until behavior, regression coverage, documentation,
and artifact/version implications agree. Release work additionally requires
background tests, GUI tests, isolated packaged installation, ZIP entry/source
hash verification, a new immutable versioned asset, and remote branch/tag/
release verification.
