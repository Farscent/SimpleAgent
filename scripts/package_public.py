"""Build an allowlisted, credential-free application archive, without course artifacts."""
import hashlib
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FILES = ["app.py", "requirements.txt", "requirements-dev.txt", ".env.example", ".gitignore", "README.md", "IMPLEMENTATION_PLAN.md", "PRODUCT.md", "DESIGN.md", "NOTICE.md", "pytest.ini", ".streamlit/config.toml", "data/README.md", "docs/DEPLOYMENT.md", "docs/TEST_REPORT.md", "docs/evaluation.json", "docs/notebook-validation.json", "scripts/__init__.py", "scripts/evaluate.py", "scripts/verify_integrity.py", "scripts/package_public.py"]


def package():
    files = [ROOT / p for p in FILES]
    files += list((ROOT / "src").glob("*.py")) + list((ROOT / "tests").glob("*.py")) + list((ROOT / "tests").glob("*.json"))
    for path in files:
        # Reject credential-like hex tokens rather than silently publishing them.
        text = path.read_text(encoding="utf-8")
        if re.search(r"(?<![a-fA-F0-9])[a-fA-F0-9]{32}(?![a-fA-F0-9])", text):
            raise ValueError(f"Review credential-like token in {path.name}")
    target = ROOT / "dist/daily-dish-app.zip"
    target.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
    print("Packaged", len(files), "allowlisted files:", target.name)
    print("SHA-256:", hashlib.sha256(target.read_bytes()).hexdigest())


if __name__ == "__main__":
    package()
