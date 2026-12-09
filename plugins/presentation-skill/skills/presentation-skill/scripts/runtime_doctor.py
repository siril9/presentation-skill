#!/usr/bin/env python3
"""Check that the local Python, Node.js, and optional render runtimes are ready."""

from __future__ import annotations

import argparse
import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any


SCHEMA_VERSION = "runtime_doctor_v1"
REPO_ROOT = Path(__file__).resolve().parent.parent
REQUIREMENTS = Path(__file__).with_name("requirements-runtime.txt")
MINIMUM_PYTHON = (3, 12)  # Required by the pinned NumPy release.
MINIMUM_NODE = (20, 9)  # Required by the pinned sharp release.
IMPORT_NAMES = {
    "python-pptx": "pptx",
    "pillow": "PIL",
    "lxml": "lxml",
    "xlsxwriter": "xlsxwriter",
    "typing-extensions": "typing_extensions",
    "contourpy": "contourpy",
    "cycler": "cycler",
    "et-xmlfile": "et_xmlfile",
    "fonttools": "fontTools",
    "kiwisolver": "kiwisolver",
    "matplotlib": "matplotlib",
    "numpy": "numpy",
    "openpyxl": "openpyxl",
    "packaging": "packaging",
    "pandas": "pandas",
    "pyarrow": "pyarrow",
    "pyparsing": "pyparsing",
    "python-dateutil": "dateutil",
    "six": "six",
}
REQUIRED_NODE_PACKAGES = ("pptxgenjs", "jszip", "sharp", "react-icons")
RENDER_REQUIRED_BINARIES = ("soffice", "pdftoppm", "pdfinfo")
RENDER_OPTIONAL_BINARIES = ("unoconvert",)
PIN_PATTERN = re.compile(r"^([A-Za-z0-9_.-]+)==([^\s;]+)$")


def normalize_distribution(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def project_venv_python() -> Path:
    if os.name == "nt":
        return REPO_ROOT / ".venv" / "Scripts" / "python.exe"
    return REPO_ROOT / ".venv" / "bin" / "python"


def in_project_venv() -> bool:
    return Path(sys.prefix).resolve() == (REPO_ROOT / ".venv").resolve()


def load_pins() -> list[tuple[str, str, str]]:
    pins: list[tuple[str, str, str]] = []
    for line_number, raw_line in enumerate(
        REQUIREMENTS.read_text(encoding="utf-8").splitlines(), start=1
    ):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = PIN_PATTERN.fullmatch(line)
        if match is None:
            raise ValueError(
                f"{REQUIREMENTS.name}:{line_number} must use an exact name==version pin"
            )
        distribution, version = match.groups()
        normalized = normalize_distribution(distribution)
        import_name = IMPORT_NAMES.get(normalized)
        if import_name is None:
            raise ValueError(
                f"{REQUIREMENTS.name}:{line_number} has no import check for {distribution}"
            )
        pins.append((distribution, version, import_name))
    return pins


def _python_install_hint() -> str:
    launcher = "py -3" if os.name == "nt" else "python3"
    return f"{launcher} scripts/runtime_doctor.py --bootstrap"


def _render_install_hint() -> str:
    if sys.platform == "darwin":
        return "brew install --cask libreoffice && brew install poppler"
    if os.name == "nt":
        return "Install LibreOffice (soffice) and Poppler (pdftoppm, pdfinfo) and add them to PATH"
    return "sudo apt-get install -y libreoffice poppler-utils"


def inspect_python_runtime() -> dict[str, Any]:
    failures: list[str] = []
    packages: list[dict[str, Any]] = []
    version = ".".join(str(part) for part in sys.version_info[:3])

    if sys.version_info < MINIMUM_PYTHON:
        failures.append(
            f"Python {MINIMUM_PYTHON[0]}.{MINIMUM_PYTHON[1]} or newer is required"
        )

    try:
        pins = load_pins()
    except (OSError, ValueError) as exc:
        failures.append(str(exc))
        pins = []

    for distribution, expected_version, import_name in pins:
        try:
            importlib.import_module(import_name)
            installed_version = importlib.metadata.version(distribution)
        except (ImportError, importlib.metadata.PackageNotFoundError) as exc:
            message = (
                f"{distribution}=={expected_version}: import {import_name!r} failed "
                f"({exc.__class__.__name__}: {exc})"
            )
            failures.append(message)
            packages.append(
                {
                    "name": distribution,
                    "expected": expected_version,
                    "installed": None,
                    "import_name": import_name,
                    "ok": False,
                    "error": message,
                }
            )
            continue
        except Exception as exc:
            message = (
                f"{distribution}=={expected_version}: import {import_name!r} raised "
                f"{exc.__class__.__name__}: {exc}"
            )
            failures.append(message)
            packages.append(
                {
                    "name": distribution,
                    "expected": expected_version,
                    "installed": None,
                    "import_name": import_name,
                    "ok": False,
                    "error": message,
                }
            )
            continue

        if installed_version != expected_version:
            message = (
                f"{distribution}: installed {installed_version}, pinned {expected_version}"
            )
            failures.append(message)
            packages.append(
                {
                    "name": distribution,
                    "expected": expected_version,
                    "installed": installed_version,
                    "import_name": import_name,
                    "ok": False,
                    "error": message,
                }
            )
        else:
            packages.append(
                {
                    "name": distribution,
                    "expected": expected_version,
                    "installed": installed_version,
                    "import_name": import_name,
                    "ok": True,
                }
            )

    return {
        "passed": not failures,
        "interpreter": sys.executable,
        "version": version,
        "pins_file": str(REQUIREMENTS.relative_to(REPO_ROOT)),
        "packages": packages,
        "failures": failures,
    }


def _probe_node_packages(node_binary: str, packages: tuple[str, ...]) -> dict[str, dict[str, Any]]:
    probe = (
        "const fs = require('fs');"
        "const path = require('path');"
        "const Module = require('module');"
        "const roots = ["
        "  process.env.PPTX_NODE_MODULES || '',"
        "  path.resolve(process.cwd(), 'node_modules'),"
        "].filter((p) => p && fs.existsSync(p));"
        "if (roots.length) {"
        "  process.env.NODE_PATH = [process.env.NODE_PATH || '', ...roots].filter(Boolean).join(path.delimiter);"
        "  Module._initPaths();"
        "}"
        "const names = JSON.parse(process.argv[1]);"
        "const out = {};"
        "for (const name of names) {"
        "  try {"
        "    const pkgPath = require.resolve(name + '/package.json', { paths: [process.cwd(), ...roots] });"
        "    const version = JSON.parse(fs.readFileSync(pkgPath, 'utf8')).version || '';"
        "    out[name] = { ok: true, version, path: pkgPath };"
        "  } catch (err) {"
        "    try {"
        "      const entry = require.resolve(name, { paths: [process.cwd(), ...roots] });"
        "      let version = '';"
        "      for (const root of roots) {"
        "        const directPkg = path.join(root, name, 'package.json');"
        "        if (fs.existsSync(directPkg)) {"
        "          try { version = JSON.parse(fs.readFileSync(directPkg, 'utf8')).version || ''; } catch (_) {}"
        "          if (version) break;"
        "        }"
        "      }"
        "      out[name] = { ok: true, version, path: entry };"
        "    } catch (inner) {"
        "      out[name] = { ok: false, version: null, error: inner.code || inner.message };"
        "    }"
        "  }"
        "}"
        "console.log(JSON.stringify(out));"
    )
    completed = subprocess.run(
        [node_binary, "-e", probe, json.dumps(list(packages))],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    if completed.returncode != 0 or not completed.stdout.strip():
        reason = (completed.stderr or completed.stdout or f"exit {completed.returncode}").strip()
        return {
            name: {"ok": False, "version": None, "error": reason}
            for name in packages
        }
    try:
        parsed = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        return {
            name: {"ok": False, "version": None, "error": f"invalid probe JSON: {exc}"}
            for name in packages
        }
    return {
        name: parsed.get(name, {"ok": False, "version": None, "error": "missing from probe"})
        for name in packages
    }


def inspect_node_runtime() -> dict[str, Any]:
    failures: list[str] = []
    minimum_node = ".".join(map(str, MINIMUM_NODE))
    node_binary = shutil.which("node")
    if not node_binary:
        failures.append(f"Node.js binary 'node' not found in PATH; install Node.js {minimum_node}+ and run npm install")
        return {
            "passed": False,
            "checked": True,
            "binary": None,
            "version": None,
            "packages": [
                {"name": name, "ok": False, "version": None, "error": "node not installed"}
                for name in REQUIRED_NODE_PACKAGES
            ],
            "failures": failures,
        }

    version_run = subprocess.run(
        [node_binary, "--version"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    node_version = (version_run.stdout or version_run.stderr or "").strip() or None
    version_match = re.match(r"^v(\d+)\.(\d+)\.\d+", node_version or "")
    if version_run.returncode != 0 or version_match is None:
        failures.append(f"Could not determine Node.js version ({node_version or 'non-zero exit'})")
    elif tuple(map(int, version_match.groups())) < MINIMUM_NODE:
        failures.append(f"Node.js {minimum_node} or newer is required (found {node_version})")

    probed = _probe_node_packages(node_binary, REQUIRED_NODE_PACKAGES)
    packages: list[dict[str, Any]] = []
    missing_packages: list[str] = []
    for name in REQUIRED_NODE_PACKAGES:
        info = probed.get(name) or {"ok": False, "version": None, "error": "not found"}
        ok = bool(info.get("ok"))
        packages.append(
            {
                "name": name,
                "ok": ok,
                "version": info.get("version"),
                **({"error": info.get("error")} if not ok else {}),
            }
        )
        if not ok:
            missing_packages.append(name)

    if missing_packages:
        failures.append(
            f"Missing required Node packages ({', '.join(missing_packages)}); run `npm install` in {REPO_ROOT}"
        )

    return {
        "passed": not failures,
        "checked": True,
        "binary": node_binary,
        "version": node_version,
        "packages": packages,
        "failures": failures,
    }


def inspect_render_toolchain(*, require_render: bool = False) -> dict[str, Any]:
    binaries: dict[str, str | None] = {}
    for name in (*RENDER_REQUIRED_BINARIES, *RENDER_OPTIONAL_BINARIES):
        binaries[name] = shutil.which(name)
    missing = [name for name in RENDER_REQUIRED_BINARIES if not binaries[name]]
    ready = not missing
    failures: list[str] = []
    warnings: list[str] = []
    if missing:
        message = (
            f"Missing slide-render tools ({', '.join(missing)}); install with: "
            f"{_render_install_hint()} (or use --skip-render / --draft for static QA)."
        )
        if require_render:
            failures.append(message)
        else:
            warnings.append(message)

    return {
        "ready": ready,
        "checked": True,
        "required": require_render,
        "binaries": binaries,
        "missing": missing,
        "failures": failures,
        "warnings": warnings,
        "install_hint": _render_install_hint(),
    }


def collect_runtime_status(
    *,
    python_only: bool = False,
    require_render: bool = False,
) -> dict[str, Any]:
    python_status = inspect_python_runtime()
    if python_only:
        node_status: dict[str, Any] = {
            "passed": True,
            "checked": False,
            "binary": None,
            "version": None,
            "packages": [],
            "failures": [],
        }
        render_status: dict[str, Any] = {
            "ready": False,
            "checked": False,
            "required": False,
            "binaries": {},
            "missing": [],
            "failures": [],
            "warnings": [],
            "install_hint": _render_install_hint(),
        }
    else:
        node_status = inspect_node_runtime()
        render_status = inspect_render_toolchain(require_render=require_render)

    failures = [
        *python_status["failures"],
        *node_status["failures"],
        *render_status["failures"],
    ]
    warnings = list(render_status.get("warnings") or [])
    return {
        "schema_version": SCHEMA_VERSION,
        "passed": not failures,
        "require_render": require_render,
        "python_only": python_only,
        "python": python_status,
        "node": node_status,
        "render": render_status,
        "failures": failures,
        "warnings": warnings,
    }


def print_install_steps(status: dict[str, Any]) -> None:
    if status["python"]["failures"]:
        print("\nInstall or repair the isolated, pinned Python runtime:")
        print(f"  {_python_install_hint()}")
    if status["node"]["checked"] and status["node"]["failures"]:
        print("\nInstall the Node.js renderer dependencies:")
        print("  npm install")
    if status["render"]["checked"] and status["render"]["failures"]:
        print("\nInstall the slide-render toolchain (LibreOffice + Poppler):")
        print(f"  {status['render']['install_hint']}")


def _print_human_report(status: dict[str, Any]) -> None:
    py = status["python"]
    print("Presentation Skill runtime doctor")
    print(f"Interpreter: {py['interpreter']}")
    print(f"Python: {py['version']}")
    print(f"Pins: {py['pins_file']}")
    for pkg in py["packages"]:
        if pkg["ok"]:
            print(f"PASS {pkg['name']}=={pkg['installed']} (import {pkg['import_name']})")

    node = status["node"]
    if node["checked"]:
        print("")
        if node["binary"]:
            print(f"Node.js: {node['version'] or 'unknown'} ({node['binary']})")
        else:
            print("Node.js: missing")
        for pkg in node["packages"]:
            if pkg["ok"]:
                ver = f"=={pkg['version']}" if pkg.get("version") else ""
                print(f"PASS node:{pkg['name']}{ver}")

    render = status["render"]
    if render["checked"]:
        print("")
        if render["ready"]:
            daemon = "yes" if render["binaries"].get("unoconvert") else "no (optional speedup)"
            print(
                "READY Render toolchain: "
                f"soffice={render['binaries']['soffice']}, "
                f"pdftoppm={render['binaries']['pdftoppm']}, "
                f"pdfinfo={render['binaries']['pdfinfo']}, "
                f"unoconvert={daemon}"
            )
        else:
            label = "FAIL" if render["required"] else "OPTIONAL"
            missing = ", ".join(render["missing"])
            print(f"{label} Render toolchain missing: {missing}")
            print(f"  Install: {render['install_hint']}")
            print("  Static draft builds (--skip-render / --draft) work without these tools.")

    if status["failures"]:
        print("\nFAIL Runtime is not ready:")
        for failure in status["failures"]:
            print(f"  - {failure}")
        print_install_steps(status)
        return

    print("\nPASS Runtime imports and renderer dependencies are ready.")


def bootstrap_runtime() -> int:
    if sys.version_info < MINIMUM_PYTHON:
        required = ".".join(map(str, MINIMUM_PYTHON))
        actual = ".".join(map(str, sys.version_info[:3]))
        print(f"FAIL Cannot bootstrap with Python {actual}. Run setup with Python {required} or newer.")
        return 1

    try:
        load_pins()
    except (OSError, ValueError) as exc:
        print(f"FAIL Cannot bootstrap runtime: {exc}")
        return 1

    venv_python = project_venv_python()
    commands = [
        [sys.executable, "-m", "venv", str(REPO_ROOT / ".venv")],
        [
            str(venv_python),
            "-m",
            "pip",
            "install",
            "--requirement",
            str(REQUIREMENTS),
        ],
        [
            str(venv_python),
            str(Path(__file__).resolve()),
            "--current-interpreter",
            "--python-only",
        ],
    ]
    for command in commands:
        try:
            completed = subprocess.run(command, cwd=REPO_ROOT, check=False)
        except OSError as exc:
            print(f"FAIL Could not run runtime setup command: {exc}")
            return 1
        if completed.returncode != 0:
            print(
                f"FAIL Runtime setup command exited {completed.returncode}: "
                f"{' '.join(command)}"
            )
            return completed.returncode
    return 0


def check_runtime(
    *,
    json_output: bool = False,
    require_render: bool = False,
    python_only: bool = False,
) -> int:
    status = collect_runtime_status(
        python_only=python_only,
        require_render=require_render,
    )
    if json_output:
        print(json.dumps(status, indent=2))
    else:
        _print_human_report(status)
    return 0 if status["passed"] else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--current-interpreter",
        action="store_true",
        help="check this interpreter instead of an existing project .venv",
    )
    parser.add_argument(
        "--bootstrap",
        action="store_true",
        help="create .venv, install the exact Python pins, and validate imports",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit machine-readable JSON diagnostics",
    )
    parser.add_argument(
        "--require-render",
        action="store_true",
        help="fail exit code when optional LibreOffice/Poppler render tools are missing",
    )
    parser.add_argument(
        "--python-only",
        action="store_true",
        help="check only the pinned Python runtime (used by --bootstrap)",
    )
    args = parser.parse_args(argv)

    if args.bootstrap:
        return bootstrap_runtime()

    venv_python = project_venv_python()
    if not args.current_interpreter and venv_python.is_file() and not in_project_venv():
        forwarded = [str(venv_python), str(Path(__file__).resolve()), "--current-interpreter"]
        if args.json:
            forwarded.append("--json")
        if args.require_render:
            forwarded.append("--require-render")
        if args.python_only:
            forwarded.append("--python-only")
        completed = subprocess.run(forwarded, check=False)
        return completed.returncode
    return check_runtime(
        json_output=args.json,
        require_render=args.require_render,
        python_only=args.python_only,
    )


if __name__ == "__main__":
    raise SystemExit(main())
