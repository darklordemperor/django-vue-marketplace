"""AST Clean Architecture & Modular Monolith import boundary tests."""

import ast
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent
APPS_ROOT = BACKEND_ROOT / "apps"
SHARED_ROOT = BACKEND_ROOT / "shared_kernel"


def _extract_imported_modules(py_file: Path) -> set[str]:
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                modules.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    return modules


def _iter_python_files(directory: Path) -> list[Path]:
    if not directory.exists():
        return []
    return [p for p in directory.rglob("*.py") if "__pycache__" not in p.parts]


def test_domain_layers_have_zero_framework_or_outer_layer_imports() -> None:
    """Domain layer must stay pure Python (no Django, DRF, infrastructure, or presentation)."""
    forbidden_prefixes = (
        "django",
        "rest_framework",
        "rest_framework_simplejwt",
        "drf_spectacular",
        "psycopg",
    )
    violations: list[str] = []

    domain_dirs = [SHARED_ROOT / "domain"] + [
        app_dir / "domain" for app_dir in APPS_ROOT.iterdir() if app_dir.is_dir()
    ]

    for domain_dir in domain_dirs:
        for py_file in _iter_python_files(domain_dir):
            for mod in _extract_imported_modules(py_file):
                if mod.startswith(forbidden_prefixes) or any(
                    seg in mod.split(".")
                    for seg in ("application", "infrastructure", "presentation")
                ):
                    rel = py_file.relative_to(BACKEND_ROOT)
                    violations.append(f"{rel} -> forbidden import '{mod}'")

    assert not violations, "Domain boundary violations:\n" + "\n".join(violations)


def test_application_layers_do_not_import_drf_or_infrastructure() -> None:
    """Application layer orchestrates domain protocols; never imports ORM models or DRF."""
    forbidden_prefixes = ("django", "rest_framework", "drf_spectacular")
    violations: list[str] = []

    app_dirs = [SHARED_ROOT / "application"] + [
        app_dir / "application" for app_dir in APPS_ROOT.iterdir() if app_dir.is_dir()
    ]

    for app_layer_dir in app_dirs:
        for py_file in _iter_python_files(app_layer_dir):
            for mod in _extract_imported_modules(py_file):
                if mod.startswith(forbidden_prefixes) or any(
                    seg in mod.split(".") for seg in ("infrastructure", "presentation")
                ):
                    rel = py_file.relative_to(BACKEND_ROOT)
                    violations.append(f"{rel} -> forbidden import '{mod}'")

    assert not violations, "Application boundary violations:\n" + "\n".join(violations)


def test_presentation_layers_never_reach_into_infrastructure_persistence() -> None:
    """Presentation views/serializers must invoke UseCases via container, never ORM models."""
    violations: list[str] = []

    for app_dir in APPS_ROOT.iterdir():
        if not app_dir.is_dir():
            continue
        for py_file in _iter_python_files(app_dir / "presentation"):
            for mod in _extract_imported_modules(py_file):
                if ".infrastructure" in mod or mod.endswith(".models"):
                    rel = py_file.relative_to(BACKEND_ROOT)
                    violations.append(f"{rel} -> forbidden import '{mod}'")

    assert not violations, "Presentation boundary violations:\n" + "\n".join(violations)


def test_modular_monolith_cross_module_infrastructure_isolation() -> None:
    """Module A must never import Module B's infrastructure directly."""
    violations: list[str] = []

    for app_dir in APPS_ROOT.iterdir():
        if not app_dir.is_dir():
            continue
        own_module = app_dir.name
        for py_file in _iter_python_files(app_dir):
            for mod in _extract_imported_modules(py_file):
                parts = mod.split(".")
                if (
                    len(parts) >= 3
                    and parts[0] == "apps"
                    and parts[1] != own_module
                    and parts[2] == "infrastructure"
                ):
                    rel = py_file.relative_to(BACKEND_ROOT)
                    violations.append(f"{rel} -> cross-module infrastructure import '{mod}'")

    assert not violations, "Cross-module violations:\n" + "\n".join(violations)
