from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from office_package_hash import office_package_normalized_sha256  # noqa: E402
from reference_deck import inspect_reference_deck, patch_reference_deck  # noqa: E402


class ReferenceDeckTests(unittest.TestCase):
    def _deck(self, path: Path) -> None:
        presentation = Presentation()
        presentation.slide_width = Inches(10)
        presentation.slide_height = Inches(5.625)
        slide = presentation.slides.add_slide(presentation.slide_layouts[6])
        title = slide.shapes.add_textbox(Inches(0.6), Inches(0.5), Inches(8.5), Inches(0.7))
        run = title.text_frame.paragraphs[0].add_run()
        run.text = "Original title"
        run.font.name = "Arial"
        run.font.size = Pt(26)
        run.font.bold = True
        body = slide.shapes.add_textbox(Inches(0.6), Inches(1.6), Inches(5.0), Inches(1.1))
        body.text_frame.text = "Untouched body"
        presentation.save(path)

    def test_guarded_text_patch_preserves_geometry_style_and_other_text(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.pptx"
            output = root / "output.pptx"
            plan_path = root / "patch.json"
            self._deck(source)
            manifest = inspect_reference_deck(source)
            slide = manifest["slides"][0]
            title = next(element for element in slide["elements"] if element["text"] == "Original title")
            body = next(element for element in slide["elements"] if element["text"] == "Untouched body")
            plan_path.write_text(
                json.dumps(
                    {
                        "schema_version": "reference_deck_patch_v1",
                        "source_manifest_sha256": manifest["manifest_sha256"],
                        "operations": [
                            {
                                "action": "replace_text",
                                "slide_id": slide["slide_id"],
                                "element_id": title["element_id"],
                                "expected_text_sha256": title["text_sha256"],
                                "text": "Updated title",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = patch_reference_deck(input_path=source, patch_path=plan_path, output_path=output)
            self.assertTrue(result["passed"], result["preservation_failures"])
            patched = inspect_reference_deck(output)
            patched_index = {
                element["element_id"]: element
                for element in patched["slides"][0]["elements"]
            }
            self.assertEqual(patched_index[title["element_id"]]["text"], "Updated title")
            self.assertEqual(patched_index[body["element_id"]]["text"], "Untouched body")
            self.assertEqual(patched_index[title["element_id"]]["geometry_sha256"], title["geometry_sha256"])
            self.assertEqual(patched_index[title["element_id"]]["style_sha256"], title["style_sha256"])

    def test_patch_is_reproducible_from_same_source(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.pptx"
            first = root / "first.pptx"
            second = root / "second.pptx"
            plan_path = root / "patch.json"
            self._deck(source)
            manifest = inspect_reference_deck(source)
            slide = manifest["slides"][0]
            title = next(element for element in slide["elements"] if element["text"] == "Original title")
            plan_path.write_text(
                json.dumps(
                    {
                        "schema_version": "reference_deck_patch_v1",
                        "operations": [
                            {
                                "action": "replace_text",
                                "slide_id": slide["slide_id"],
                                "element_id": title["element_id"],
                                "expected_text_sha256": title["text_sha256"],
                                "text": "Reproducible title",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            patch_reference_deck(input_path=source, patch_path=plan_path, output_path=first)
            patch_reference_deck(input_path=source, patch_path=plan_path, output_path=second)
            self.assertEqual(
                office_package_normalized_sha256(first),
                office_package_normalized_sha256(second),
            )

    def test_stale_text_precondition_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.pptx"
            plan_path = root / "patch.json"
            self._deck(source)
            manifest = inspect_reference_deck(source)
            slide = manifest["slides"][0]
            title = next(element for element in slide["elements"] if element["text"] == "Original title")
            plan_path.write_text(
                json.dumps(
                    {
                        "schema_version": "reference_deck_patch_v1",
                        "operations": [
                            {
                                "action": "replace_text",
                                "slide_id": slide["slide_id"],
                                "element_id": title["element_id"],
                                "expected_text_sha256": "0" * 64,
                                "text": "Should fail",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "precondition"):
                patch_reference_deck(input_path=source, patch_path=plan_path, output_path=root / "out.pptx")

    def test_reference_workspace_persists_preservation_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.pptx"
            workspace = root / "workspace"
            self._deck(source)

            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "init_deck_workspace.py"),
                    "--workspace",
                    str(workspace),
                    "--title",
                    "Reference edit",
                    "--reference-pptx",
                    str(source),
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            workspace_manifest = json.loads(
                (workspace / "workspace.json").read_text(encoding="utf-8")
            )
            self.assertEqual(
                workspace_manifest["reference_deck_manifest"],
                "reference_deck_manifest.json",
            )
            persisted = json.loads(
                (workspace / "reference_deck_manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(
                persisted["manifest_sha256"],
                inspect_reference_deck(source)["manifest_sha256"],
            )

    def test_multiparagraph_text_patch_preserves_run_styles(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "multi.pptx"
            presentation = Presentation()
            presentation.slide_width = Inches(10)
            presentation.slide_height = Inches(5.625)
            slide = presentation.slides.add_slide(presentation.slide_layouts[6])
            box = slide.shapes.add_textbox(Inches(0.6), Inches(0.6), Inches(8.0), Inches(2.0))
            r1 = box.text_frame.paragraphs[0].add_run()
            r1.text = "Heading line"
            r1.font.name, r1.font.size, r1.font.bold = "Arial", Pt(18), True
            p2 = box.text_frame.add_paragraph()
            r2 = p2.add_run()
            r2.text = "Detail line"
            r2.font.name, r2.font.size = "Arial", Pt(14)
            presentation.save(source)

            manifest = inspect_reference_deck(source)
            slide_info = manifest["slides"][0]
            el = slide_info["elements"][0]

            for idx, replacement in enumerate(
                ("Updated heading\nUpdated detail", "Single line only", "Line 1\nLine 2\nLine 3")
            ):
                output = root / f"out-{idx}.pptx"
                plan_path = root / f"plan-{idx}.json"
                plan_path.write_text(
                    json.dumps(
                        {
                            "schema_version": "reference_deck_patch_v1",
                            "source_manifest_sha256": manifest["manifest_sha256"],
                            "operations": [
                                {
                                    "action": "replace_text",
                                    "slide_id": slide_info["slide_id"],
                                    "element_id": el["element_id"],
                                    "expected_text_sha256": el["text_sha256"],
                                    "text": replacement,
                                }
                            ],
                        }
                    ),
                    encoding="utf-8",
                )
                result = patch_reference_deck(input_path=source, patch_path=plan_path, output_path=output)
                self.assertTrue(result["passed"], result["preservation_failures"])
                patched = inspect_reference_deck(output)["slides"][0]["elements"][0]
                self.assertEqual(patched["text"], replacement)
                self.assertEqual(patched["style_sha256"], el["style_sha256"])

    def test_guarded_table_cell_patch_preserves_other_cells_and_styles(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "table.pptx"
            output = root / "patched.pptx"
            plan_path = root / "plan.json"
            presentation = Presentation()
            presentation.slide_width = Inches(10)
            presentation.slide_height = Inches(5.625)
            slide = presentation.slides.add_slide(presentation.slide_layouts[6])
            table_shape = slide.shapes.add_table(2, 2, Inches(0.6), Inches(1.2), Inches(8.0), Inches(1.6))
            values = [["Metric", "Value"], ["Latency", "42 ms"]]
            for r in range(2):
                for c in range(2):
                    run = table_shape.table.cell(r, c).text_frame.paragraphs[0].add_run()
                    run.text = values[r][c]
                    run.font.name = "Arial"
                    run.font.size = Pt(14 if r == 0 else 12)
                    run.font.bold = r == 0
            presentation.save(source)

            manifest = inspect_reference_deck(source)
            slide_info = manifest["slides"][0]
            tbl_el = next(el for el in slide_info["elements"] if el["object_kind"] == "table")
            self.assertTrue(tbl_el["editable"])
            target_cell = next(c for c in tbl_el["table"]["cells"] if c["row"] == 1 and c["col"] == 1)

            plan_path.write_text(
                json.dumps(
                    {
                        "schema_version": "reference_deck_patch_v1",
                        "source_manifest_sha256": manifest["manifest_sha256"],
                        "operations": [
                            {
                                "action": "replace_table_cell",
                                "slide_id": slide_info["slide_id"],
                                "element_id": tbl_el["element_id"],
                                "row": 1,
                                "col": 1,
                                "expected_text_sha256": target_cell["text_sha256"],
                                "text": "38 ms",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = patch_reference_deck(input_path=source, patch_path=plan_path, output_path=output)
            self.assertTrue(result["passed"], result["preservation_failures"])
            patched_tbl = inspect_reference_deck(output)["slides"][0]["elements"][0]["table"]
            cells_by_coord = {(c["row"], c["col"]): c for c in patched_tbl["cells"]}
            self.assertEqual(cells_by_coord[(1, 1)]["text"], "38 ms")
            self.assertEqual(cells_by_coord[(1, 1)]["style_sha256"], target_cell["style_sha256"])
            self.assertEqual(cells_by_coord[(0, 0)]["text"], "Metric")
            self.assertEqual(cells_by_coord[(1, 0)]["text"], "Latency")

            # Stale precondition and out-of-bounds indices must fail.
            bad_plan = root / "bad.json"
            bad_plan.write_text(
                json.dumps(
                    {
                        "schema_version": "reference_deck_patch_v1",
                        "operations": [
                            {
                                "action": "replace_table_cell",
                                "slide_id": slide_info["slide_id"],
                                "element_id": tbl_el["element_id"],
                                "row": 1,
                                "col": 1,
                                "expected_text_sha256": "0" * 64,
                                "text": "99 ms",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "precondition"):
                patch_reference_deck(input_path=source, patch_path=bad_plan, output_path=root / "bad-out.pptx")

            oob_plan = root / "oob.json"
            oob_plan.write_text(
                json.dumps(
                    {
                        "schema_version": "reference_deck_patch_v1",
                        "operations": [
                            {
                                "action": "replace_table_cell",
                                "slide_id": slide_info["slide_id"],
                                "element_id": tbl_el["element_id"],
                                "row": 5,
                                "col": 0,
                                "expected_text_sha256": target_cell["text_sha256"],
                                "text": "oops",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "out of bounds"):
                patch_reference_deck(input_path=source, patch_path=oob_plan, output_path=root / "oob-out.pptx")

    def test_mixed_style_cell_accepts_single_span_edit_and_rejects_ambiguous_edits(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.pptx"
            output = root / "patched.pptx"
            plan_path = root / "plan.json"
            presentation = Presentation()
            slide = presentation.slides.add_slide(presentation.slide_layouts[6])
            table = slide.shapes.add_table(1, 1, Inches(1), Inches(1), Inches(5), Inches(1)).table
            paragraph = table.cell(0, 0).text_frame.paragraphs[0]
            first = paragraph.add_run()
            first.text, first.font.bold = "Orange ", True
            second = paragraph.add_run()
            second.text, second.font.italic = "blue", True
            presentation.save(source)
            original_bytes = source.read_bytes()

            manifest = inspect_reference_deck(source)
            item = manifest["slides"][0]
            element = item["elements"][0]
            operation = {
                "action": "replace_table_cell",
                "slide_id": item["slide_id"],
                "element_id": element["element_id"],
                "row": 0,
                "col": 0,
                "expected_text_sha256": element["table"]["cells"][0]["text_sha256"],
            }
            plan = {
                "schema_version": "reference_deck_patch_v1",
                "source_manifest_sha256": manifest["manifest_sha256"],
                "operations": [operation],
            }
            cli = SCRIPTS / "present.py"
            command = [
                sys.executable, str(cli), "patch", "--input", str(source),
                "--patch", str(plan_path), "--output", str(output),
            ]
            operation["text"] = "Orange green"
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            result = subprocess.run(command, cwd=root, capture_output=True, text=True, check=True)
            self.assertTrue(json.loads(result.stdout)["passed"])
            patched_runs = Presentation(output).slides[0].shapes[0].table.cell(0, 0).text_frame.paragraphs[0].runs
            self.assertEqual([(r.text, r.font.bold, r.font.italic) for r in patched_runs], [
                ("Orange ", True, None), ("green", None, True)
            ])

            output_bytes = output.read_bytes()
            for text in ("Red green", "Orange dark blue"):
                with self.subTest(text=text):
                    operation["text"] = text
                    plan_path.write_text(json.dumps(plan), encoding="utf-8")
                    result = subprocess.run(command, cwd=root, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertIn("formatting runs", result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertEqual(source.read_bytes(), original_bytes)
                    self.assertEqual(output.read_bytes(), output_bytes)

    def test_pptxgenjs_duplicate_shape_id_table_cell_patch_and_preservation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "demo.pptx"
            output = root / "patched.pptx"
            plan_path = root / "plan.json"

            build = subprocess.run(
                [
                    "node",
                    str(SCRIPTS / "build_deck_pptxgenjs.js"),
                    "--outline",
                    str(ROOT / "examples" / "outline.json"),
                    "--output",
                    str(source),
                    "--style-preset",
                    "lab-report",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(build.returncode, 0, build.stderr or build.stdout)

            manifest = inspect_reference_deck(source)
            for slide_info in manifest["slides"]:
                element_ids = [el["element_id"] for el in slide_info["elements"]]
                self.assertEqual(
                    len(element_ids),
                    len(set(element_ids)),
                    f"Duplicate element_id on {slide_info['slide_id']}: {element_ids}",
                )

            table_slide = next(
                slide_info
                for slide_info in manifest["slides"]
                if any(el["object_kind"] == "table" for el in slide_info["elements"])
            )
            tbl_el = next(el for el in table_slide["elements"] if el["object_kind"] == "table")
            same_raw_id = [
                el for el in table_slide["elements"] if el["shape_id"] == tbl_el["shape_id"]
            ]
            # pptxgenjs emits colliding raw shape_id for table + shape on the same slide;
            # disambiguation must expose unique element_ids and resolve the table cleanly.
            self.assertGreaterEqual(len(same_raw_id), 2)
            self.assertIn("#", tbl_el["element_id"])

            target_cell = next(
                c for c in tbl_el["table"]["cells"] if c["row"] == 1 and c["col"] == 1
            )
            untouched_cell = next(
                c for c in tbl_el["table"]["cells"] if c["row"] == 0 and c["col"] == 0
            )
            colliding_other = next(
                el for el in same_raw_id if el["element_id"] != tbl_el["element_id"]
            )

            plan_path.write_text(
                json.dumps(
                    {
                        "schema_version": "reference_deck_patch_v1",
                        "source_manifest_sha256": manifest["manifest_sha256"],
                        "operations": [
                            {
                                "action": "replace_table_cell",
                                "slide_id": table_slide["slide_id"],
                                "element_id": tbl_el["element_id"],
                                "row": 1,
                                "col": 1,
                                "expected_text_sha256": target_cell["text_sha256"],
                                "text": "Updated verified refuge capacity",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            result = patch_reference_deck(
                input_path=source,
                patch_path=plan_path,
                output_path=output,
            )
            self.assertTrue(result["passed"], result["preservation_failures"])

            patched_manifest = inspect_reference_deck(output)
            patched_slide = next(
                s for s in patched_manifest["slides"] if s["slide_id"] == table_slide["slide_id"]
            )
            patched_by_id = {el["element_id"]: el for el in patched_slide["elements"]}
            patched_tbl = patched_by_id[tbl_el["element_id"]]["table"]
            patched_cells = {(c["row"], c["col"]): c for c in patched_tbl["cells"]}
            self.assertEqual(patched_cells[(1, 1)]["text"], "Updated verified refuge capacity")
            self.assertEqual(patched_cells[(1, 1)]["style_sha256"], target_cell["style_sha256"])
            self.assertEqual(patched_cells[(0, 0)]["text"], untouched_cell["text"])
            self.assertEqual(
                patched_by_id[colliding_other["element_id"]]["text_sha256"],
                colliding_other["text_sha256"],
            )
            self.assertEqual(
                patched_by_id[colliding_other["element_id"]]["geometry_sha256"],
                colliding_other["geometry_sha256"],
            )


if __name__ == "__main__":
    unittest.main()
