#!/usr/bin/env python3
"""
Create, validate, and runtime-verify the WinterSafe AI AWS Lambda ZIP artifact.

Runs inside the Linux Python 3.12 build container.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

DEV_PKG_RE = re.compile(
    r"^(pytest|_pytest|pytest_asyncio|pip_audit)($|[/-]|\.)|"
    r"^(pytest|pytest_asyncio|pip_audit)-[^/]+\.dist-info/"
)
ENV_FILE_RE = re.compile(r"(^|/)\.env($|\.)")
APP_TEST_RE = re.compile(r"^(tests|app/tests)/")
VENV_GIT_RE = re.compile(r"(^|/)(\.venv|venv|\.git)/")
CACHE_RE = re.compile(r"(^|/)__pycache__/|\.pyc$")
WIN_BIN_RE = re.compile(r"\.(pyd|dll|exe)$", re.IGNORECASE)
PYDANTIC_CORE_SO_RE = re.compile(r"^pydantic_core/_pydantic_core\.cpython-312-.*linux.*\.so$")


def should_skip_during_zip(rel_posix: str) -> bool:
    if ENV_FILE_RE.search(rel_posix):
        return True
    if APP_TEST_RE.search(rel_posix):
        return True
    if VENV_GIT_RE.search(rel_posix):
        return True
    if CACHE_RE.search(rel_posix):
        return True
    return False


def cleanup_build_dir(build_dir: Path) -> None:
    """Remove caches, secrets, venvs, git metadata, and app tests inside build_dir."""
    resolved_root = build_dir.resolve()
    removed_dirs = 0
    removed_files = 0

    for root, dirs, files in os.walk(resolved_root, topdown=True):
        root_path = Path(root)
        # Prune excluded directories
        for d in list(dirs):
            dir_path = root_path / d
            rel_posix = dir_path.relative_to(resolved_root).as_posix()
            if d in ("__pycache__", ".git", ".venv", "venv") or rel_posix in ("tests", "app/tests"):
                shutil.rmtree(dir_path)
                dirs.remove(d)
                removed_dirs += 1

        # Remove excluded files (.pyc, .env, .env.*)
        for filename in files:
            if filename.endswith(".pyc") or filename == ".env" or filename.startswith(".env."):
                file_path = root_path / filename
                file_path.unlink()
                removed_files += 1

    print(f"    Cleanup complete (removed {removed_dirs} dirs, {removed_files} files)")


def create_zip(build_dir: Path, output_zip: Path) -> int:
    entry_count = 0
    with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(build_dir):
            dirs[:] = sorted(
                d for d in dirs if d not in ("__pycache__", ".git", ".venv", "venv")
            )
            for filename in sorted(files):
                filepath = Path(root) / filename
                rel_posix = filepath.relative_to(build_dir).as_posix()
                if should_skip_during_zip(rel_posix):
                    continue
                zf.write(filepath, arcname=rel_posix)
                entry_count += 1
    return entry_count


def validate_zip(output_zip: Path) -> tuple[int, int]:
    with zipfile.ZipFile(output_zip, "r") as zf:
        infos = zf.infolist()
        names = [info.filename for info in infos]
        uncompressed_bytes = sum(info.file_size for info in infos)

    if any("\\" in name for name in names):
        bad = [name for name in names if "\\" in name]
        print("Offending backslash archive entries:", file=sys.stderr)
        for entry in bad[:20]:
            print(f"  - {entry}", file=sys.stderr)
        raise SystemExit("Validation failed: archive contains backslash paths.")

    required_exact = ["lambda_function.py", "app/main.py"]
    for req in required_exact:
        if req not in names:
            raise SystemExit(f"Validation failed: required entry missing: {req}")

    if not any(name.startswith("fastapi/") for name in names):
        raise SystemExit("Validation failed: fastapi/ package missing from ZIP.")
    if not any(name.startswith("mangum/") for name in names):
        raise SystemExit("Validation failed: mangum/ package missing from ZIP.")
    if not any(PYDANTIC_CORE_SO_RE.search(name) for name in names):
        raise SystemExit(
            "Validation failed: Linux CPython 3.12 pydantic_core native binary missing."
        )

    offenders: list[str] = []
    for name in names:
        is_unsafe = name.startswith("/") or bool(re.search(r"(^|/)\.\.(/|$)", name))
        is_env = bool(ENV_FILE_RE.search(name))
        is_dev = bool(DEV_PKG_RE.search(name))
        is_app_test = bool(APP_TEST_RE.search(name))
        is_venv_git = bool(VENV_GIT_RE.search(name))
        is_cache = bool(CACHE_RE.search(name))
        is_win_bin = bool(WIN_BIN_RE.search(name))

        if (
            is_unsafe
            or is_env
            or is_dev
            or is_app_test
            or is_venv_git
            or is_cache
            or is_win_bin
        ):
            offenders.append(name)

    if offenders:
        print("Offending archive entries:", file=sys.stderr)
        for entry in offenders:
            print(f"  - {entry}", file=sys.stderr)
        raise SystemExit(
            f"Validation failed: {len(offenders)} excluded/unsafe entry(s) found."
        )

    compressed_bytes = output_zip.stat().st_size
    return compressed_bytes, uncompressed_bytes


def verify_runtime(output_zip: Path, health_event_path: Path) -> None:
    if not health_event_path.is_file():
        raise SystemExit(f"Runtime verification failed: missing event file {health_event_path}")

    with tempfile.TemporaryDirectory(prefix="wintersafe-verify-") as tmpdir:
        verify_dir = Path(tmpdir)
        with zipfile.ZipFile(output_zip, "r") as zf:
            zf.extractall(verify_dir)

        # Run import + invocation in a clean subprocess without GEMINI_API_KEY
        # so site-packages from the host image cannot mask missing dependencies.
        env = os.environ.copy()
        env.pop("GEMINI_API_KEY", None)
        env["ENVIRONMENT"] = "production"
        env["DEBUG"] = "False"
        env["PYTHONPATH"] = str(verify_dir)

        runner_code = (
            "import json, sys\n"
            "from pathlib import Path\n"
            "from lambda_function import lambda_handler\n"
            "assert callable(lambda_handler), 'lambda_handler is not callable'\n"
            f"event = json.loads(Path({str(health_event_path)!r}).read_text(encoding='utf-8'))\n"
            "resp = lambda_handler(event, None)\n"
            "assert isinstance(resp, dict), f'Unexpected response type: {type(resp)}'\n"
            "status = resp.get('statusCode')\n"
            "body_raw = resp.get('body', '')\n"
            "body = json.loads(body_raw) if isinstance(body_raw, str) else body_raw\n"
            "assert status == 200, f'Expected HTTP 200, got {status}: {body_raw}'\n"
            "print(json.dumps({'statusCode': status, 'body': body}))\n"
        )

        proc = subprocess.run(
            [sys.executable, "-c", runner_code],
            cwd=str(verify_dir),
            env=env,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            print("Runtime verification stdout:", proc.stdout, file=sys.stderr)
            print("Runtime verification stderr:", proc.stderr, file=sys.stderr)
            raise SystemExit(
                f"Runtime verification failed with exit code {proc.returncode}"
            )
        print(f"==> Runtime verification PASSED: {proc.stdout.strip()}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Create and validate WinterSafe Lambda ZIP")
    parser.add_argument("--build-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--health-event", required=True, type=Path)
    args = parser.parse_args()

    if not args.build_dir.is_dir():
        raise SystemExit(f"Build directory does not exist: {args.build_dir}")

    if args.output.exists():
        args.output.unlink()

    print(f"==> Cleaning build directory: {args.build_dir}")
    cleanup_build_dir(args.build_dir)

    print(f"==> Creating ZIP archive: {args.output}")
    entry_count = create_zip(args.build_dir, args.output)
    print(f"    Entries added: {entry_count}")

    print("==> Validating ZIP archive structure and exclusions...")
    compressed_bytes, uncompressed_bytes = validate_zip(args.output)
    print(
        f"    Archive validation PASSED "
        f"(compressed={compressed_bytes} bytes, uncompressed={uncompressed_bytes} bytes)"
    )

    print("==> Verifying extracted Lambda handler with health-event.json (no GEMINI_API_KEY)...")
    verify_runtime(args.output, args.health_event)


if __name__ == "__main__":
    main()
