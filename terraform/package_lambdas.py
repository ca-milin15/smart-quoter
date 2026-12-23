#!/usr/bin/env python3
"""Build one AWS Lambda ZIP per standalone worker project."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
FUNCTIONS_ROOT = REPOSITORY_ROOT / "backend" / "functions"
PROJECTS = {
    "api": REPOSITORY_ROOT / "backend" / "api",
    "researcher_orchestrator": FUNCTIONS_ROOT / "researcher_orchestrator",
    "researcher_a": FUNCTIONS_ROOT / "researcher_a",
    "researcher_b": FUNCTIONS_ROOT / "researcher_b",
    "quoter_analyzer": FUNCTIONS_ROOT / "quoter_analyzer",
    "quoter_host": FUNCTIONS_ROOT / "quoter_host",
    "report_builder": FUNCTIONS_ROOT / "report_builder",
}


def build_package(function_name: str, output_dir: Path) -> Path:
    project_dir = PROJECTS[function_name]
    requirements = project_dir / "requirements.txt"
    if not requirements.is_file():
        raise FileNotFoundError(f"Requirements file not found: {requirements}")

    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f"{function_name}-") as temporary_dir:
        package_dir = Path(temporary_dir) / "package"
        package_dir.mkdir()
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "--only-binary=:all:",
                "--platform",
                "manylinux2014_x86_64",
                "--implementation",
                "cp",
                "--python-version",
                "3.11",
                "--abi",
                "cp311",
                "--target",
                str(package_dir),
                "--requirement",
                str(requirements),
            ],
            check=True,
        )

        backend_package = package_dir / "backend"
        backend_package.mkdir()
        shutil.copy2(
            REPOSITORY_ROOT / "backend" / "__init__.py",
            backend_package / "__init__.py",
        )

        if function_name == "api":
            destination = backend_package / "api"
        else:
            functions_package = backend_package / "functions"
            functions_package.mkdir()
            shutil.copy2(
                FUNCTIONS_ROOT / "__init__.py",
                functions_package / "__init__.py",
            )
            destination = functions_package / function_name
        shutil.copytree(
            project_dir,
            destination,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
        )

        archive_path = output_dir / f"{function_name}.zip"
        temporary_archive = output_dir / f"{function_name}.zip.tmp"
        try:
            with zipfile.ZipFile(
                temporary_archive,
                mode="w",
                compression=zipfile.ZIP_DEFLATED,
                compresslevel=6,
            ) as archive:
                for path in package_dir.rglob("*"):
                    if path.is_file() and "__pycache__" not in path.parts:
                        archive.write(path, path.relative_to(package_dir))
            temporary_archive.replace(archive_path)
        finally:
            temporary_archive.unlink(missing_ok=True)

    return archive_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--function",
        choices=tuple(PROJECTS),
        action="append",
        dest="functions",
        help="Build only this function; may be supplied more than once.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "dist",
    )
    args = parser.parse_args()

    for function_name in args.functions or PROJECTS:
        output = build_package(function_name, args.output_dir.resolve())
        print(f"Built {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
