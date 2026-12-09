from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
PRESENT = ROOT / "scripts" / "present.py"
sys.path.insert(0, str(ROOT / "scripts"))

import present  # noqa: E402


class PresentCliTests(unittest.TestCase):
    def test_catalog_reports_all_presets_grammars_and_variants(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(PRESENT), "catalog", "--json"],
            cwd=tempfile.gettempdir(),
            capture_output=True,
            text=True,
            check=True,
        )
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["counts"]["presets"], 13)
        self.assertEqual(payload["counts"]["grammars"], 8)
        self.assertEqual(payload["counts"]["content_variants"], 16)
        self.assertEqual(payload["counts"]["structural_slide_types"], 2)
        self.assertIn("lab-report", {item["name"] for item in payload["presets"]})
        self.assertIn("scientific-evidence-plate", {item["grammar_id"] for item in payload["grammars"]})
        self.assertIn("scientific-figure", {item["variant"] for item in payload["variants"]})

        for kind in ("presets", "grammars", "variants"):
            sub = subprocess.run(
                [sys.executable, str(PRESENT), "catalog", kind],
                cwd=tempfile.gettempdir(),
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertTrue(sub.stdout.strip())

    def test_brief_and_intake_pretty_flag_and_invalid_preset_message(self) -> None:
        compact = subprocess.run(
            [sys.executable, str(PRESENT), "brief", "--topic", "Lab review"],
            cwd=tempfile.gettempdir(),
            capture_output=True,
            text=True,
            check=True,
        )
        pretty = subprocess.run(
            [sys.executable, str(PRESENT), "brief", "--topic", "Lab review", "--pretty"],
            cwd=tempfile.gettempdir(),
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(len(compact.stdout.strip().splitlines()), 1)
        self.assertGreater(len(pretty.stdout.strip().splitlines()), 10)
        self.assertEqual(json.loads(compact.stdout), json.loads(pretty.stdout))

        intake_pretty = subprocess.run(
            [sys.executable, str(PRESENT), "intake", "--prompt", "Board decision", "--pretty"],
            cwd=tempfile.gettempdir(),
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertGreater(len(intake_pretty.stdout.strip().splitlines()), 5)

        bad = subprocess.run(
            [sys.executable, str(PRESENT), "brief", "--topic", "Demo", "--style-preset", "nonexistent-preset"],
            cwd=tempfile.gettempdir(),
            capture_output=True,
            text=True,
        )
        self.assertEqual(bad.returncode, 2)
        self.assertIn("lab-report", bad.stderr)
        self.assertNotIn("Traceback", bad.stderr)

    def test_doctor_forwarding(self) -> None:
        args = present._parser().parse_args(["doctor", "--bootstrap", "--json", "--require-render"])
        with patch.object(present, "_run", return_value=0) as run:
            self.assertEqual(args.handler(args), 0)
        run.assert_called_once_with("runtime_doctor.py", ["--bootstrap", "--json", "--require-render"])

    def test_public_brief_recognizes_comparable_values_in_the_supplied_prose(self) -> None:
        readme = (ROOT / "examples/library_pickup/README.md").read_text(encoding="utf-8")
        source = next(line.removeprefix("> ") for line in readme.splitlines() if line.startswith("> "))
        base_command = [
            sys.executable, str(PRESENT), "brief", "--topic", "Friday evening library pickup",
            "--prompt", source, "--slides", "4",
        ]
        for profile in ("auto", "fast"):
            with self.subTest(profile=profile):
                result = subprocess.run(
                    [*base_command, "--profile", profile], cwd=tempfile.gettempdir(),
                    capture_output=True, text=True, check=True,
                )
                brief = json.loads(result.stdout)
                self.assertEqual(brief["agent_profile"], "balanced" if profile == "auto" else "fast")
                self.assertEqual(brief["user_request"], source)
                self.assertEqual(brief["source_content_shapes"], ["chart", "table"])
                self.assertNotIn("comparison-2col", brief["requested_variants"])
                if profile == "fast":
                    sequence = brief["route_candidates"][0]["starter_sequence"]
                    self.assertEqual(sequence[1]["variant"], "chart")

    def test_validate_forwarding(self) -> None:
        args = present._parser().parse_args(["validate", "--outline", "examples/outline.json", "--strict", "--json"])
        with patch.object(present, "_run", return_value=0) as run:
            self.assertEqual(args.handler(args), 0)
        run.assert_called_once_with(
            "preflight.py",
            ["--outline", str(Path("examples/outline.json").resolve()), "--strict"],
            suppress_stderr=True,
        )

    def test_init_and_build_forwarding(self) -> None:
        args = present._parser().parse_args([
            "init",
            "--workspace", "ws",
            "--title", "Demo",
            "--reference-pptx", "ref.pptx",
            "--source-outline", "src.json",
            "--followup-edit",
            "--audit-packet",
        ])
        with patch.object(present, "_run", return_value=0) as run:
            self.assertEqual(args.handler(args), 0)
        run.assert_called_once_with(
            "init_deck_workspace.py",
            [
                "--workspace", str(Path("ws").resolve()),
                "--title", "Demo",
                "--style-preset", "auto",
                "--agent-profile", "auto",
                "--reference-pptx", str(Path("ref.pptx").resolve()),
                "--source-outline", str(Path("src.json").resolve()),
                "--followup-edit",
                "--emit-start-packet",
            ],
        )

        # Default non-draft build includes --accessibility; --no-accessibility opts out.
        build_default = present._parser().parse_args([
            "build", "--workspace", "ws", "--scaffold-data-artifacts", "--data-path", "data.csv", "--auto-bind-artifacts",
        ])
        with patch.object(present, "_run", return_value=0) as run:
            self.assertEqual(build_default.handler(build_default), 0)
        forwarded = run.call_args.args[1]
        self.assertIn("--accessibility", forwarded)
        self.assertIn("--scaffold-data-artifacts", forwarded)
        self.assertIn("--auto-bind-artifacts", forwarded)
        self.assertIn(str(Path("data.csv").resolve()), forwarded)

        build_no_a11y = present._parser().parse_args(["build", "--workspace", "ws", "--no-accessibility", "--skip-render"])
        with patch.object(present, "_run", return_value=0) as run:
            self.assertEqual(build_no_a11y.handler(build_no_a11y), 0)
        forwarded = run.call_args.args[1]
        self.assertNotIn("--accessibility", forwarded)
        self.assertIn("--skip-render", forwarded)

    def test_finalize_skip_render_and_wrapper_subcommands(self) -> None:
        fin = present._parser().parse_args([
            "finalize", "--outline", "in.json", "--output", "out.pptx", "--skip-render",
        ])
        with patch.object(present, "_run", return_value=0) as run:
            self.assertEqual(fin.handler(fin), 0)
        self.assertIn("--skip-render", run.call_args.args[1])

        qa = present._parser().parse_args([
            "qa", "--pptx", "deck.pptx", "--outline", "in.json", "--out-dir", "qa-out",
            "--skip-render", "--accessibility", "--strict-accessibility",
        ])
        with patch.object(present, "_run", return_value=0) as run:
            self.assertEqual(qa.handler(qa), 0)
        self.assertEqual(run.call_args.args[0], "qa_gate.py")
        self.assertIn("--skip-render", run.call_args.args[1])
        self.assertIn("--accessibility", run.call_args.args[1])
        self.assertIn("--strict-accessibility", run.call_args.args[1])

        patch_args = present._parser().parse_args([
            "patch", "--input", "in.pptx", "--patch", "plan.json", "--output", "out.pptx", "--report", "rep.json",
        ])
        with patch.object(present, "_run", return_value=0) as run:
            self.assertEqual(patch_args.handler(patch_args), 0)
        run.assert_called_once_with(
            "reference_deck.py",
            [
                "patch",
                "--input", str(Path("in.pptx").resolve()),
                "--plan", str(Path("plan.json").resolve()),
                "--output", str(Path("out.pptx").resolve()),
                "--report", str(Path("rep.json").resolve()),
            ],
        )

        ext_style = present._parser().parse_args([
            "extract-style", "--input", "in.pptx", "--output", "rep.json", "--recursive",
        ])
        with patch.object(present, "_run", return_value=0) as run:
            self.assertEqual(ext_style.handler(ext_style), 0)
        self.assertEqual(run.call_args.args[0], "extract_pptx_style.py")
        self.assertIn("--report", run.call_args.args[1])
        self.assertIn("--recursive", run.call_args.args[1])

        scaf = present._parser().parse_args([
            "scaffold-data", "--workspace", "ws", "--data-path", "a.csv", "--run", "--bind-outline",
        ])
        with patch.object(present, "_run", return_value=0) as run:
            self.assertEqual(scaf.handler(scaf), 0)
        self.assertEqual(run.call_args.args[0], "scaffold_figure_artifacts.py")
        self.assertIn("--run", run.call_args.args[1])
        self.assertIn("--bind-outline", run.call_args.args[1])

    def test_example_outline_validates_and_finalizes_from_external_cwd(self) -> None:
        example = ROOT / "examples" / "outline.json"
        outline_data = json.loads(example.read_text(encoding="utf-8"))
        self.assertTrue(outline_data.get("title"))

        val = subprocess.run(
            [sys.executable, str(PRESENT), "validate", "--outline", str(example), "--strict", "--json"],
            cwd=tempfile.gettempdir(),
            capture_output=True,
            text=True,
        )
        self.assertIn(val.returncode, (0, 1), val.stdout + val.stderr)
        parsed = json.loads(val.stdout)
        self.assertEqual(parsed["error_count"], 0)

        with tempfile.TemporaryDirectory(prefix="present-cli-smoke-") as tmp:
            out_pptx = Path(tmp) / "demo.pptx"
            qa_dir = Path(tmp) / "demo-qa"
            fin = subprocess.run(
                [
                    sys.executable,
                    str(PRESENT),
                    "finalize",
                    "--outline", str(example),
                    "--output", str(out_pptx),
                    "--qa-dir", str(qa_dir),
                    "--skip-render",
                ],
                cwd=tmp,
                capture_output=True,
                text=True,
            )
            self.assertEqual(fin.returncode, 0, fin.stdout + fin.stderr)
            self.assertTrue(out_pptx.is_file())
            receipt = json.loads((qa_dir / "finalize_receipt.json").read_text(encoding="utf-8"))
            self.assertTrue(receipt["passed"])
            self.assertEqual(receipt["render_status"], "skipped")

            # Verify inspect without --output prints valid JSON manifest to stdout from external CWD.
            insp = subprocess.run(
                [sys.executable, str(PRESENT), "inspect", "--input", str(out_pptx)],
                cwd=tmp,
                capture_output=True,
                text=True,
                check=True,
            )
            manifest = json.loads(insp.stdout)
            self.assertEqual(manifest["slide_count"], len(outline_data["slides"]))


if __name__ == "__main__":
    unittest.main()
