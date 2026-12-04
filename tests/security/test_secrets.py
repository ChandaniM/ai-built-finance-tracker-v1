"""T-060: no secrets in the repo. Runs detect-secrets against the reviewed baseline (the same
check CI runs on `git ls-files`). A finding that is not in .secrets.baseline fails the test."""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {
    ".git", ".venv", ".cache", ".tools", "node_modules", "media", "__pycache__",
    ".pytest_cache", ".ruff_cache", "showcase",
    "audit",  # generated browser-audit output (docs/03-design/audit): dev-only one-time URLs
}  # fmt: skip
SUFFIXES = {".py", ".md", ".yml", ".yaml", ".toml", ".txt", ".json", ".html", ".css", ".js", ".ini"}
# Generated QA output, never hand-written code: the accessibility scan results (T-061) and the
# git-ignored e2e artifacts (T-062). Excluded by path prefix so tests/a11y code is still scanned.
SKIP_PREFIXES = ("docs/qa/a11y/", "tests/e2e/artifacts/")
NAMES = {"Dockerfile", ".env.example", ".dockerignore", ".gitignore"}


def scan_files() -> list[str]:
    found = []
    for path in ROOT.rglob("*"):
        rel = path.relative_to(ROOT)
        if not path.is_file() or SKIP_DIRS & set(rel.parts):
            continue
        if rel.as_posix().startswith(SKIP_PREFIXES):
            continue
        if path.suffix in SUFFIXES or path.name in NAMES:
            found.append(str(rel))
    return sorted(found)


def test_no_unreviewed_secrets_in_repo(monkeypatch):
    """Scan with the baseline's own plugins and filters; fail on any hit not in the baseline.
    (Uses the library API, not the git-based hook, so it runs where git is not installed.)"""
    pytest.importorskip("detect_secrets", reason="detect-secrets not installed")
    from detect_secrets import SecretsCollection
    from detect_secrets.settings import transient_settings

    baseline = json.loads((ROOT / ".secrets.baseline").read_text())
    reviewed = {
        (fname, item["hashed_secret"])
        for fname, items in baseline["results"].items()
        for item in items
    }
    monkeypatch.chdir(ROOT)  # baseline paths are relative to the repo root
    files = [f for f in scan_files() if f != ".secrets.baseline"]
    assert len(files) > 50
    with transient_settings(
        {"plugins_used": baseline["plugins_used"], "filters_used": baseline["filters_used"]}
    ):
        found = SecretsCollection()
        for name in files:
            found.scan_file(name)
    new = [
        f"{fname}:{s.line_number} {s.type}"
        for fname, s in found
        if (fname, s.secret_hash) not in reviewed
    ]
    assert new == [], f"unreviewed secret findings (add real fixes, not baseline entries): {new}"


def test_env_example_has_only_dummy_values():
    text = (ROOT / ".env.example").read_text()
    for line in text.splitlines():
        if line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        if any(w in name for w in ("SECRET", "PASSWORD", "KEY", "TOKEN")):
            assert value.strip() == "" or any(
                w in value.lower() for w in ("change", "dummy", "local", "example", "replace")
            ), name


def test_settings_files_hold_no_secret_literals():
    for name in ("base", "prod", "staging"):
        text = (ROOT / "src/config/settings" / f"{name}.py").read_text()
        for needle in ('SECRET_KEY = "', "SECRET_KEY = '", 'PASSWORD": "', 'PASSWORD = "'):
            assert needle not in text, (name, needle)
