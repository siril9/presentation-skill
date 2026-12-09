from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import runtime_doctor  # noqa: E402


class RuntimeDoctorTests(unittest.TestCase):
    def _ok_python(self) -> dict:
        return {
            "passed": True,
            "interpreter": sys.executable,
            "version": "3.14.0",
            "pins_file": "scripts/requirements-runtime.txt",
            "packages": [],
            "failures": [],
        }

    def _ok_node(self) -> dict:
        return {
            "passed": True,
            "checked": True,
            "binary": "/usr/local/bin/node",
            "version": "v22.0.0",
            "packages": [
                {"name": pkg, "ok": True, "version": "1.0.0"}
                for pkg in runtime_doctor.REQUIRED_NODE_PACKAGES
            ],
            "failures": [],
        }

    def test_missing_node_fails_with_npm_install_hint(self) -> None:
        with patch("runtime_doctor.shutil.which", return_value=None):
            node = runtime_doctor.inspect_node_runtime()
        self.assertFalse(node["passed"])
        self.assertTrue(any("npm install" in item for item in node["failures"]))

    def test_older_node_fails_even_with_installed_packages(self) -> None:
        fake_ver = unittest.mock.Mock(returncode=0, stdout="v20.8.1\n", stderr="")
        probed = {name: {"ok": True} for name in runtime_doctor.REQUIRED_NODE_PACKAGES}
        with (
            patch("runtime_doctor.shutil.which", return_value="/usr/local/bin/node"),
            patch("runtime_doctor.subprocess.run", return_value=fake_ver),
            patch("runtime_doctor._probe_node_packages", return_value=probed),
        ):
            node = runtime_doctor.inspect_node_runtime()
        self.assertFalse(node["passed"])
        self.assertIn("Node.js 20.9 or newer is required", node["failures"][0])

    def test_older_python_stops_bootstrap_before_creating_venv(self) -> None:
        output = io.StringIO()
        with (
            patch("runtime_doctor.sys.version_info", (3, 11, 9)),
            patch("runtime_doctor.subprocess.run") as run,
            redirect_stdout(output),
        ):
            self.assertEqual(runtime_doctor.bootstrap_runtime(), 1)
        run.assert_not_called()
        self.assertIn("Python 3.12 or newer", output.getvalue())

    def test_missing_node_modules_fails_with_package_list(self) -> None:
        probed = {
            "pptxgenjs": {"ok": True, "version": "4.0.1"},
            "jszip": {"ok": False, "version": None, "error": "MODULE_NOT_FOUND"},
            "sharp": {"ok": False, "version": None, "error": "MODULE_NOT_FOUND"},
            "react-icons": {"ok": True, "version": "5.6.0"},
        }
        fake_ver = unittest.mock.Mock(returncode=0, stdout="v22.0.0\n", stderr="")
        with (
            patch("runtime_doctor.shutil.which", return_value="/usr/local/bin/node"),
            patch("runtime_doctor.subprocess.run", return_value=fake_ver),
            patch("runtime_doctor._probe_node_packages", return_value=probed),
        ):
            node = runtime_doctor.inspect_node_runtime()
        self.assertFalse(node["passed"])
        self.assertTrue(any("jszip, sharp" in item and "npm install" in item for item in node["failures"]))

    def test_missing_optional_render_tools_pass_by_default_and_fail_when_required(self) -> None:
        with (
            patch("runtime_doctor.inspect_python_runtime", return_value=self._ok_python()),
            patch("runtime_doctor.inspect_node_runtime", return_value=self._ok_node()),
            patch("runtime_doctor.shutil.which", return_value=None),
        ):
            optional_status = runtime_doctor.collect_runtime_status(require_render=False)
            required_status = runtime_doctor.collect_runtime_status(require_render=True)
        self.assertTrue(optional_status["passed"])
        self.assertFalse(optional_status["render"]["ready"])
        self.assertEqual(
            optional_status["render"]["missing"],
            list(runtime_doctor.RENDER_REQUIRED_BINARIES),
        )
        self.assertTrue(optional_status["warnings"])
        self.assertFalse(optional_status["failures"])

        self.assertFalse(required_status["passed"])
        self.assertTrue(required_status["render"]["failures"])
        self.assertTrue(required_status["failures"])

    def test_json_output_is_structured_and_parseable(self) -> None:
        buf = io.StringIO()
        with (
            patch("runtime_doctor.inspect_python_runtime", return_value=self._ok_python()),
            patch("runtime_doctor.inspect_node_runtime", return_value=self._ok_node()),
            patch("runtime_doctor.shutil.which", side_effect=lambda name: f"/usr/bin/{name}"),
            redirect_stdout(buf),
        ):
            rc = runtime_doctor.check_runtime(json_output=True, require_render=True)
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["schema_version"], runtime_doctor.SCHEMA_VERSION)
        self.assertTrue(payload["passed"])
        self.assertTrue(payload["python"]["passed"])
        self.assertTrue(payload["node"]["passed"])
        self.assertTrue(payload["render"]["ready"])

    def test_python_only_skips_node_and_render(self) -> None:
        with patch("runtime_doctor.inspect_python_runtime", return_value=self._ok_python()):
            status = runtime_doctor.collect_runtime_status(python_only=True)
        self.assertTrue(status["passed"])
        self.assertTrue(status["python_only"])
        self.assertFalse(status["node"]["checked"])
        self.assertFalse(status["render"]["checked"])


if __name__ == "__main__":
    unittest.main()
