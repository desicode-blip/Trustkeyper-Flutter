"""Enforce dependency direction and deployment/data-policy ownership."""

import ast
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


def imports(path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            yield node.module or ""


@pytest.mark.parametrize(
    "directory,forbidden",
    [
        (
            "functions/backend/domain",
            (
                "backend.api",
                "backend.infrastructure",
                "firebase",
                "google.cloud",
                "flask",
                "httpx",
                "requests",
            ),
        ),
        (
            "functions/backend/shared",
            (
                "backend.api",
                "backend.infrastructure",
                "firebase",
                "google.cloud",
                "flask",
                "httpx",
                "requests",
                "pypdf",
                "PIL",
            ),
        ),
        (
            "website/api/web_api/domain",
            (
                "web_api.persistence",
                "web_api.integrations",
                "flask",
                "google.cloud",
                "httpx",
                "requests",
            ),
        ),
    ],
)
def test_domain_and_shared_code_do_not_import_frameworks_or_adapters(
    directory, forbidden
):
    for path in (ROOT / directory).rglob("*.py"):
        for module in imports(path):
            assert not module.startswith(forbidden), (
                f"{path.relative_to(ROOT)} imports {module}"
            )


def test_api_modules_do_not_query_firestore_directly():
    for path in (ROOT / "functions/backend/api").rglob("*.py"):
        if path.name == "transport.py":
            continue
        assert not any(
            module.startswith(("firebase_admin", "google.cloud"))
            for module in imports(path)
        )
        tree = ast.parse(path.read_text(encoding="utf-8"))
        assert not any(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr
            in ("doc", "collection", "where", "orderBy", "runTransaction")
            for node in ast.walk(tree)
        ), str(path)


def test_runtime_sources_exclude_test_fixtures_and_database_policy():
    assert {p.name for p in (ROOT / "functions/backend").glob("*.py")} == {
        "__init__.py",
        "bootstrap.py",
    }
    for name in ("test_ported", "test_python", "test_emulator", "reference_js"):
        assert not (ROOT / "functions" / name).exists()
    assert (ROOT / "tests/backend_reference/package.json").is_file()
    for config_file in ("firebase.json", "firebase.python-emulators.json"):
        config = json.loads((ROOT / config_file).read_text())
        assert config["firestore"] == {
            "rules": "database/firestore.rules",
            "indexes": "database/firestore.indexes.json",
        }
        assert config["storage"]["rules"] == "database/storage.rules"
        assert config["functions"][0]["source"] == "functions"
    for name in ("firestore.rules", "firestore.indexes.json", "storage.rules"):
        assert (ROOT / "database" / name).is_file()
        assert not (ROOT / name).exists()


def test_managed_document_widget_uses_frontend_data_gateway():
    source = (ROOT / "apps/flutter_app/lib/src/tk2/tk2_plan_screens.dart").read_text()
    assert "data/managed_document_repository.dart" in source
    assert "firebase_storage" not in source and "FirebaseStorage" not in source
    assert "managedDocuments.save" in source and "managedDocuments.url" in source


def test_website_transport_does_not_access_database_or_delivery_adapters():
    modules = list(imports(ROOT / "website/api/web_api/http.py"))
    assert not any(
        m.startswith(
            ("web_api.persistence", "web_api.integrations", "google.cloud", "httpx")
        )
        for m in modules
    )
