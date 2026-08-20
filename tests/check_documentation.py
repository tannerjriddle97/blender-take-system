"""Fast repository documentation consistency checks with no Blender import."""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
REQUIRED = (
    "AGENTS.md",
    "AI_CONTEXT.md",
    "ARCHITECTURE.md",
    "CONTRIBUTING.md",
    "CHANGELOG.md",
    "README.md",
    "BLENDER_TAKE_SYSTEM_HANDOFF.md",
    "UI_OVERHAUL_HANDOFF.md",
    "blender_take_system/README.md",
)
MARKDOWN_LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def fail(message: str) -> None:
    raise AssertionError(message)


def assignment_value(path: Path, name: str):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if any(isinstance(target, ast.Name) and target.id == name for target in node.targets):
            return ast.literal_eval(node.value)
    fail(f"Missing literal assignment {name} in {path.relative_to(ROOT)}")


def check_links() -> int:
    checked = 0
    for markdown in ROOT.rglob("*.md"):
        if ".git" in markdown.parts:
            continue
        text = markdown.read_text(encoding="utf-8")
        for match in MARKDOWN_LINK.finditer(text):
            target = match.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path_text = unquote(target.split("#", 1)[0])
            if not path_text:
                continue
            checked += 1
            resolved = (markdown.parent / path_text).resolve()
            if not resolved.exists():
                fail(
                    f"Broken relative link in {markdown.relative_to(ROOT)}: {target}"
                )
    return checked


def check_ui_classes_registered() -> int:
    """Every declared panel/UIList must be listed in ``ui.CLASSES``.

    v0.7.0 shipped two fully written panels that were never added to
    ``CLASSES`` and so never registered, while six documents went on
    describing them. This is the cheapest possible guard against a repeat: it
    is pure AST and needs no Blender.
    """

    ui_path = ROOT / "blender_take_system" / "ui.py"
    tree = ast.parse(ui_path.read_text(encoding="utf-8"), filename=str(ui_path))
    declared = [
        node.name
        for node in tree.body
        if isinstance(node, ast.ClassDef)
        and node.name.startswith(("TS_PT_", "TS_UL_"))
    ]
    listed = set()
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if not any(
            isinstance(target, ast.Name) and target.id == "CLASSES"
            for target in node.targets
        ):
            continue
        listed = {
            element.id
            for element in node.value.elts
            if isinstance(element, ast.Name)
        }
    if not declared:
        fail("No TS_PT_/TS_UL_ classes found in ui.py")
    orphaned = [name for name in declared if name not in listed]
    if orphaned:
        fail(
            "ui.py declares UI classes missing from ui.CLASSES (they would "
            f"never register): {', '.join(sorted(orphaned))}"
        )
    unknown = sorted(listed - set(declared))
    if unknown:
        fail(f"ui.CLASSES lists undeclared names: {', '.join(unknown)}")
    return len(declared)


def main() -> None:
    missing = [path for path in REQUIRED if not (ROOT / path).is_file()]
    if missing:
        fail(f"Missing canonical documentation: {', '.join(missing)}")

    bl_info = assignment_value(ROOT / "blender_take_system" / "__init__.py", "bl_info")
    schema = assignment_value(ROOT / "blender_take_system" / "engine.py", "SCHEMA_VERSION")
    version = tuple(bl_info["version"])
    version_text = ".".join(str(part) for part in version)

    context = (ROOT / "AI_CONTEXT.md").read_text(encoding="utf-8")
    root_readme = (ROOT / "README.md").read_text(encoding="utf-8")
    engineering = (ROOT / "BLENDER_TAKE_SYSTEM_HANDOFF.md").read_text(encoding="utf-8")
    ui_handoff = (ROOT / "UI_OVERHAUL_HANDOFF.md").read_text(encoding="utf-8")
    combined = "\n".join(
        path.read_text(encoding="utf-8")
        for path in ROOT.rglob("*.md")
        if ".git" not in path.parts
    )

    expected_context = f"addon_version=({','.join(map(str, version))})"
    checks = {
        expected_context: expected_context in context,
        f"persistent_schema={schema}": f"persistent_schema={schema}" in context,
        f"release=v{version_text}": f"release=v{version_text}" in context,
        f"Current release: **{version_text}": f"Current release: **{version_text}" in root_readme,
        f"Add-on version: `{version_text}`": f"Add-on version: `{version_text}`" in engineering,
        "RECENT_CHANGE_LOG": "## RECENT_CHANGE_LOG" in context,
        "OPEN_WORK": "## OPEN_WORK" in context,
        "RISKS": "## RISKS" in context,
        "UI completion marker": "Status: completed" in ui_handoff,
        "UI completed phases": all(
            re.search(
                rf"^### Phase {letter} - .* \[completed\]$",
                ui_handoff,
                flags=re.MULTILINE,
            )
            for letter in "ABCDEF"
        ),
        "obsolete repository path absent": "C:\\Codex_Playpen\\blender-take-system" not in combined,
    }
    failed = [label for label, ok in checks.items() if not ok]
    if failed:
        fail("Documentation consistency failures: " + "; ".join(failed))

    link_count = check_links()
    ui_class_count = check_ui_classes_registered()
    print(
        "TAKE_SYSTEM_DOCUMENTATION_OK",
        {
            "version": version,
            "schema": schema,
            "required": len(REQUIRED),
            "relative_links": link_count,
            "ui_classes": ui_class_count,
        },
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"TAKE_SYSTEM_DOCUMENTATION_FAILED: {exc}", file=sys.stderr)
        raise
