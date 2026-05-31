# Optional: export sample ZIP for Playwright file upload
# Generated from apps/api/app/tests/fixtures/sample_react_fastapi_project.py

from pathlib import Path

from app.tests.fixtures.sample_react_fastapi_project import build_project_zip

if __name__ == "__main__":
    target = Path(__file__).resolve().parent / "shop-demo.zip"
    target.write_bytes(build_project_zip())
    print(f"Wrote {target} ({target.stat().st_size} bytes)")
