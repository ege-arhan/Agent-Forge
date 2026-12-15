"""Locate the built-in offline demo independently of the working directory."""

from pathlib import Path


def demo_paths() -> tuple[Path, Path]:
    """Return the starter suite and scripted agent from the wheel or editable checkout."""
    package = Path(__file__).resolve().parent
    root = package / "_demo"
    if not root.is_dir() and package.parent.name == "src":
        root = package.parent.parent / "examples"
    return root / "benchmarks/starter.yaml", root / "agents/scripted-demo.yaml"
