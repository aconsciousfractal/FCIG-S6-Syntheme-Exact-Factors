#!/usr/bin/env python3
"""Fail-closed certification for the public S6 exact-factor package."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "MANIFEST_SHA256.txt"
RELEASE_MANIFEST = ROOT / "RELEASE_SHA256.txt"
PDF_REL = "paper/A_Syntheme_Transversal_and_Exact_Left_Factor_Orbits_in_S6.pdf"
PDF = ROOT / PDF_REL
EXPECTED_VERSION = "1.0.1"
EXPECTED_DATE = "2026-08-04"
EXPECTED_REPOSITORY = "https://github.com/aconsciousfractal/FCIG-S6-Syntheme-Exact-Factors"
EXCLUDED_DIRS = {".git", "__pycache__", ".pytest_cache", "tmp"}
EXCLUDED_SUFFIXES = {
    ".aux",
    ".bbl",
    ".blg",
    ".fdb_latexmk",
    ".fls",
    ".log",
    ".out",
    ".toc",
}
TEXT_SUFFIXES = {".bib", ".cff", ".json", ".md", ".py", ".tex", ".txt"}
NONPACKAGE_MARKERS = (
    "P" + "APP",
    "HAN" + "/FRAMEWORK",
    "Gate" + "-Disciplined-Computational-Mathematics",
    "CLAIM" + "_LEVEL_CROSSWALK",
)
WINDOWS_ABSOLUTE_RE = re.compile(r"(?i)(?:[A-Z]:\\(?:Users|Documents|Repos(?:itories)?)\\|/Users/[^/\s]+/)")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def package_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT)
        if not path.is_file() or any(part in EXCLUDED_DIRS for part in relative.parts):
            continue
        if relative.as_posix() in {MANIFEST.name, PDF_REL}:
            continue
        if path.suffix.lower() in EXCLUDED_SUFFIXES or path.name.endswith("~"):
            continue
        files.append(path)
    return sorted(files, key=lambda item: item.relative_to(ROOT).as_posix())


def computed_manifest_text() -> str:
    return "".join(
        f"{sha256(path)}  {path.relative_to(ROOT).as_posix()}\n"
        for path in package_files()
    )


def computed_release_manifest_text() -> str:
    return f"{sha256(PDF)}  {PDF_REL}\n" if PDF.is_file() else ""


def text_files() -> list[Path]:
    candidates = package_files() + [MANIFEST]
    return [path for path in candidates if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES]


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify without writing")
    mode.add_argument("--write", action="store_true", help="refresh manifests, then verify")
    args = parser.parse_args()

    expected_release_manifest = computed_release_manifest_text()
    if args.write:
        RELEASE_MANIFEST.write_text(expected_release_manifest, encoding="utf-8", newline="\n")
    expected_manifest = computed_manifest_text()
    if args.write:
        MANIFEST.write_text(expected_manifest, encoding="utf-8", newline="\n")

    checks: list[dict[str, object]] = []

    def check(identifier: str, passed: bool, observed: object) -> None:
        checks.append({"id": identifier, "passed": bool(passed), "observed": observed})

    actual_manifest = MANIFEST.read_text(encoding="utf-8") if MANIFEST.is_file() else None
    actual_release_manifest = (
        RELEASE_MANIFEST.read_text(encoding="utf-8") if RELEASE_MANIFEST.is_file() else None
    )
    check("manifest.exact", actual_manifest == expected_manifest, actual_manifest)
    check(
        "release_manifest.exact",
        actual_release_manifest == expected_release_manifest,
        actual_release_manifest,
    )

    pdfs = sorted(path.relative_to(ROOT).as_posix() for path in ROOT.rglob("*.pdf"))
    check("pdf.single_canonical", pdfs == [PDF_REL], pdfs)

    cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    reproduce = (ROOT / "REPRODUCE.md").read_text(encoding="utf-8")
    check(
        "citation.version",
        bool(re.search(rf'^version:\s*["\']?{re.escape(EXPECTED_VERSION)}["\']?\s*$', cff, re.M)),
        EXPECTED_VERSION,
    )
    check(
        "citation.date",
        bool(re.search(rf'^date-released:\s*["\']?{re.escape(EXPECTED_DATE)}["\']?\s*$', cff, re.M)),
        EXPECTED_DATE,
    )
    check("citation.repository", EXPECTED_REPOSITORY in cff, EXPECTED_REPOSITORY)
    check("readme.version", f"`v{EXPECTED_VERSION}`" in readme, EXPECTED_VERSION)
    check("reproduce.version", f"`v{EXPECTED_VERSION}`" in reproduce, EXPECTED_VERSION)
    check("replay.read_only_documented", "replay_exact_factors.py --verify" in readme and "replay_exact_factors.py --verify" in reproduce, True)

    replay_path = ROOT / "artifacts/replay_result.json"
    replay = json.loads(replay_path.read_text(encoding="utf-8"))
    validation = replay.get("validation", {})
    check("replay.validation", validation.get("overall_pass") is True, validation)
    check("replay.payload", replay.get("payload_sha256") == "ca43676403419559b2c1bd307d7be372b8587572fd284ac537d88ecb3d82d683", replay.get("payload_sha256"))

    assembly = json.loads((ROOT / "artifacts/assembly_record.json").read_text(encoding="utf-8"))
    replay_record = assembly.get("replay", {})
    check("assembly.release_version", assembly.get("release_version") == EXPECTED_VERSION, assembly.get("release_version"))
    check("assembly.date", assembly.get("date") == EXPECTED_DATE, assembly.get("date"))
    check("assembly.input_hash", replay_record.get("input_sha256") == sha256(ROOT / "data/fixed_row_data.json"), replay_record.get("input_sha256"))
    check("assembly.result_hash", replay_record.get("result_sha256") == sha256(replay_path), replay_record.get("result_sha256"))
    check("assembly.script_hash", replay_record.get("script_sha256") == sha256(ROOT / "scripts/replay_exact_factors.py"), replay_record.get("script_sha256"))

    forbidden_hits: list[str] = []
    absolute_hits: list[str] = []
    for path in text_files():
        relative = path.relative_to(ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        for marker in NONPACKAGE_MARKERS:
            if marker.lower() in text.lower() or marker.lower() in relative.lower():
                forbidden_hits.append(f"{relative}: {marker}")
        if relative != "scripts/check_public_package.py" and WINDOWS_ABSOLUTE_RE.search(text):
            absolute_hits.append(relative)
    check("surface.no_nonpackage_markers", not forbidden_hits, forbidden_hits)
    check("surface.no_personal_absolute_paths", not absolute_hits, absolute_hits)

    failed = [item for item in checks if not item["passed"]]
    summary = {
        "status": "passed" if not failed else "failed",
        "mode": "write" if args.write else "check",
        "checks_total": len(checks),
        "checks_failed": len(failed),
        "manifest_files": len(package_files()),
        "public_release_allowed": not failed,
    }
    print(json.dumps(summary, indent=2))
    if failed:
        print(json.dumps({"failed_checks": failed}, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
