from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import warnings
from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
PY_RUNTIME = ROOT / "scripts" / "python_runtime.py"
PRESENT = ROOT / "scripts" / "present.py"


def _make_sample_pptx(path: Path) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # Slide 1: Cover
    s1 = prs.slides.add_slide(blank)
    tb = s1.shapes.add_textbox(Inches(0.8), Inches(1.2), Inches(11.0), Inches(1.2))
    p = tb.text_frame.paragraphs[0]
    p.text = "Cool-Roof Pilot Evaluation"
    p.font.size = Pt(36)
    sub = s1.shapes.add_textbox(Inches(0.8), Inches(2.5), Inches(10.0), Inches(0.8))
    sp = sub.text_frame.paragraphs[0]
    sp.text = "Neighborhood cooling metrics and decision options"
    sp.font.size = Pt(18)
    s1.notes_slide.notes_text_frame.text = "Opening note for committee."

    # Slide 2: Table slide
    s2 = prs.slides.add_slide(blank)
    t2 = s2.shapes.add_textbox(Inches(0.7), Inches(0.4), Inches(11.0), Inches(0.8))
    p2 = t2.text_frame.paragraphs[0]
    p2.text = "Neighborhood Comparison"
    p2.font.size = Pt(28)
    tbl_shape = s2.shapes.add_table(3, 3, Inches(0.7), Inches(1.5), Inches(11.5), Inches(3.0))
    tbl = tbl_shape.table
    headers = ["District", "Roof Area (m2)", "Peak Cooling (C)"]
    rows = [["North", "12,400", "-2.4"], ["South", "9,800", "-1.9"]]
    for c, h in enumerate(headers):
        tbl.cell(0, c).text = h
    for r, row in enumerate(rows, start=1):
        for c, val in enumerate(row):
            tbl.cell(r, c).text = val
    ftr = s2.shapes.add_textbox(Inches(0.7), Inches(7.0), Inches(10.0), Inches(0.35))
    ftr.text_frame.paragraphs[0].text = "Source: S1 municipal sensor logs"

    # Slide 3: Section divider
    s3 = prs.slides.add_slide(blank)
    t3 = s3.shapes.add_textbox(Inches(1.0), Inches(2.6), Inches(11.0), Inches(1.0))
    p3 = t3.text_frame.paragraphs[0]
    p3.text = "Implementation Plan"
    p3.font.size = Pt(34)

    # Slide 4: Bullet slide
    s4 = prs.slides.add_slide(blank)
    t4 = s4.shapes.add_textbox(Inches(0.7), Inches(0.4), Inches(11.0), Inches(0.8))
    p4 = t4.text_frame.paragraphs[0]
    p4.text = "Pilot Operating Guardrails"
    p4.font.size = Pt(28)
    b4 = s4.shapes.add_textbox(Inches(0.7), Inches(1.5), Inches(11.0), Inches(4.0))
    tf = b4.text_frame
    tf.paragraphs[0].text = "Require pre-installation baseline roof logging."
    for item in (
        "Cap per-building microgrant at $12,000.",
        "Publish monthly reflectance audit tables.",
        "Trigger expansion only after 120-day review.",
    ):
        para = tf.add_paragraph()
        para.text = item

    prs.save(str(path))


class ExtractOutlineAndStyleTests(unittest.TestCase):
    def test_extract_chart_data_round_trips_to_editable_charts(self) -> None:
        with tempfile.TemporaryDirectory(prefix="extract-chart-roundtrip-") as tmp:
            root = Path(tmp)
            source = root / "source.pptx"
            outline_path = root / "outline.json"
            rebuilt = root / "rebuilt.pptx"
            presentation = Presentation()
            presentation.slide_width, presentation.slide_height = Inches(13.333), Inches(7.5)
            cover = presentation.slides.add_slide(presentation.slide_layouts[0])
            cover.shapes.title.text = "Regional margins"
            cover.placeholders[1].text = "Observed and target values for the regional operating review"
            categories = ["East", "North & South", "West"]
            expected_series = [("Observed", [0.125, -7.75, 0]), ("Target", [1, -0.0015, 125])]
            types = (XL_CHART_TYPE.BAR_CLUSTERED, XL_CHART_TYPE.COLUMN_CLUSTERED, XL_CHART_TYPE.LINE)
            for chart_type in types:
                slide = presentation.slides.add_slide(presentation.slide_layouts[5])
                slide.shapes.title.text = f"Margins in {chart_type.name.replace('_', ' ').lower()} form"
                data = CategoryChartData()
                data.categories = categories
                for name, values in expected_series:
                    data.add_series(name, values)
                slide.shapes.add_chart(
                    chart_type, Inches(2), Inches(2), Inches(7), Inches(4), data
                )
                footer = slide.shapes.add_textbox(Inches(1), Inches(7), Inches(11), Inches(0.3))
                footer.text = "Source: Regional margin report"
            presentation.save(source)
            original_pptx = source.read_bytes()

            result = subprocess.run(
                [sys.executable, str(PRESENT), "extract-outline", "--input", str(source),
                 "--output", str(outline_path)],
                cwd=root, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("Native charts omitted", result.stderr)
            original_outline = outline_path.read_bytes()
            outline = json.loads(original_outline)
            self.assertNotIn("extraction_warnings", outline)
            for index, slide in enumerate(outline["slides"][1:]):
                self.assertEqual(slide["variant"], "chart")
                self.assertEqual(slide["sources"], ["Regional margin report"])
                self.assertEqual(slide["chart"]["categories"], categories)
                self.assertEqual(
                    [(series["name"], series["values"]) for series in slide["chart"]["series"]],
                    expected_series,
                )
                if index < 2:
                    self.assertEqual(slide["chart"]["options"]["barDir"], ("bar", "col")[index])
                else:
                    self.assertEqual(slide["chart"]["type"], "line")

            result = subprocess.run(
                [sys.executable, str(PRESENT), "finalize", "--outline", str(outline_path),
                 "--output", str(rebuilt), "--qa-dir", str(root / "qa"), "--skip-render"],
                cwd=root, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(source.read_bytes(), original_pptx)
            self.assertEqual(outline_path.read_bytes(), original_outline)
            for slide, expected_type in zip(list(Presentation(rebuilt).slides)[1:], types, strict=True):
                chart, = [shape.chart for shape in slide.shapes if shape.has_chart]
                if expected_type == XL_CHART_TYPE.LINE:
                    self.assertIn(chart.chart_type, (XL_CHART_TYPE.LINE, XL_CHART_TYPE.LINE_MARKERS))
                else:
                    self.assertEqual(chart.chart_type, expected_type)
                self.assertEqual([category.label for category in chart.plots[0].categories], categories)
                self.assertEqual(
                    [(series.name, list(series.values)) for series in chart.series], expected_series
                )
                with warnings.catch_warnings():
                    warnings.filterwarnings("ignore", message="Workbook contains no stylesheet")
                    workbook = load_workbook(BytesIO(chart.part.chart_workbook.xlsx_part.blob), read_only=True)
                try:
                    header, *rows = list(workbook.active.values)
                    self.assertEqual(workbook.active["B4"].data_type, "n")
                    self.assertEqual(header[1:], tuple(name for name, _ in expected_series))
                    self.assertEqual(
                        rows,
                        [
                            (category, *(series[1][index] for series in expected_series))
                            for index, category in enumerate(categories)
                        ],
                    )
                finally:
                    workbook.close()

    def test_extract_outline_reports_omitted_charts_and_keeps_long_bullet_lists(self) -> None:
        with tempfile.TemporaryDirectory(prefix="extract-outline-loss-") as tmp:
            root = Path(tmp)
            source = root / "source.pptx"
            extracted = root / "outline.json"
            presentation = Presentation()
            cover = presentation.slides.add_slide(presentation.slide_layouts[0])
            cover.shapes.title.text = "Evidence review"
            chart_slide = presentation.slides.add_slide(presentation.slide_layouts[5])
            chart_slide.shapes.title.text = "Margin by year"
            chart_data = CategoryChartData()
            chart_data.categories = ["2024", "2025"]
            chart_data.add_series("Margin", [15, 29])
            group = chart_slide.shapes.add_group_shape()
            group.shapes.add_chart(
                XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(1), Inches(2), Inches(7), Inches(4), chart_data
            )
            bullet_slide = presentation.slides.add_slide(presentation.slide_layouts[5])
            bullet_slide.shapes.title.text = "Checklist"
            bullets = [f"Retain item {index}." for index in range(1, 8)]
            box = bullet_slide.shapes.add_textbox(Inches(1), Inches(2), Inches(7), Inches(4))
            box.text = "\n".join(bullets)
            combined = presentation.slides.add_slide(presentation.slide_layouts[5])
            combined.shapes.title.text = "Chart and interpretation"
            combined.shapes.add_chart(
                XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(1), Inches(2), Inches(5), Inches(4), chart_data
            )
            body = combined.shapes.add_textbox(Inches(7), Inches(2), Inches(2), Inches(1))
            body.text = "Two clear trends"
            stacked = presentation.slides.add_slide(presentation.slide_layouts[5])
            stacked.shapes.title.text = "Stacked margin by year"
            stacked.shapes.add_chart(
                XL_CHART_TYPE.COLUMN_STACKED, Inches(1), Inches(2), Inches(7), Inches(4), chart_data
            )
            incomplete = presentation.slides.add_slide(presentation.slide_layouts[5])
            incomplete.shapes.title.text = "Incomplete margin by year"
            partial_data = CategoryChartData()
            partial_data.categories = ["2024", "2025"]
            partial_data.add_series("Margin", [15, None])
            incomplete.shapes.add_chart(
                XL_CHART_TYPE.LINE, Inches(1), Inches(2), Inches(7), Inches(4), partial_data
            )
            presentation.save(source)

            result = subprocess.run(
                [sys.executable, str(PRESENT), "extract-outline", "--input", str(source), "--output", str(extracted)],
                cwd=root,
                capture_output=True,
                text=True,
                check=True,
            )
            outline = json.loads(extracted.read_text(encoding="utf-8"))
            warnings = outline["extraction_warnings"]
            self.assertEqual([warning["slide_index"] for warning in warnings], [2, 4, 5, 6])
            self.assertTrue(all(warning["code"] == "native_charts_omitted" for warning in warnings))
            self.assertIn("slide 2: Native charts omitted (1)", result.stderr)
            self.assertIn("other content", warnings[1]["message"])
            self.assertIn("type or plot combination", warnings[2]["message"])
            self.assertIn("missing numeric values", warnings[3]["message"])
            self.assertEqual(outline["slides"][2]["bullets"], bullets)

    def test_extract_outline_format_round_trips_through_preflight_and_build(self) -> None:
        with tempfile.TemporaryDirectory(prefix="extract-outline-roundtrip-") as tmp:
            root = Path(tmp)
            src_pptx = root / "source.pptx"
            out_outline = root / "extracted_outline.json"
            rebuilt_pptx = root / "rebuilt.pptx"
            _make_sample_pptx(src_pptx)

            extract = subprocess.run(
                [
                    sys.executable,
                    str(PRESENT),
                    "extract-outline",
                    "--input", str(src_pptx),
                    "--format", "outline",
                    "--style-preset", "lab-report",
                    "--output", str(out_outline),
                ],
                cwd=tmp,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(extract.returncode, 0)
            outline = json.loads(out_outline.read_text(encoding="utf-8"))
            self.assertEqual(outline["title"], "Cool-Roof Pilot Evaluation")
            self.assertEqual(outline["deck_style"]["style_preset"], "lab-report")
            self.assertEqual(outline["deck_style"]["composition_grammar"], "scientific-evidence-plate")
            self.assertEqual(outline["deck_style"]["readability_contract"]["min_body_pt"], 16)
            self.assertEqual(len(outline["slides"]), 4)
            self.assertEqual(outline["slides"][0]["type"], "title")
            self.assertEqual(outline["slides"][0]["notes"], "Opening note for committee.")
            self.assertEqual(outline["slides"][1]["variant"], "table")
            self.assertEqual(outline["slides"][1]["table"]["headers"], ["District", "Roof Area (m2)", "Peak Cooling (C)"])
            self.assertEqual(outline["slides"][1]["sources"], ["S1 municipal sensor logs"])
            self.assertEqual(outline["slides"][2]["type"], "section")
            self.assertEqual(outline["slides"][3]["variant"], "standard")
            self.assertEqual(len(outline["slides"][3]["bullets"]), 4)

            # Must pass preflight with 0 blocking errors.
            val = subprocess.run(
                [sys.executable, str(PRESENT), "validate", "--outline", str(out_outline), "--strict", "--json"],
                cwd=tmp,
                capture_output=True,
                text=True,
            )
            self.assertIn(val.returncode, (0, 1), val.stdout + val.stderr)
            report = json.loads(val.stdout)
            self.assertEqual(report["error_count"], 0, report)

            # Must compile cleanly through pptxgenjs renderer.
            build = subprocess.run(
                [
                    "node",
                    str(ROOT / "scripts" / "build_deck_pptxgenjs.js"),
                    "--outline", str(out_outline),
                    "--output", str(rebuilt_pptx),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(build.returncode, 0)
            self.assertTrue(rebuilt_pptx.is_file())
            self.assertEqual(len(Presentation(str(rebuilt_pptx)).slides), 4)

    def test_pptxgenjs_example_deck_round_trips_cleanly_through_finalize(self) -> None:
        with tempfile.TemporaryDirectory(prefix="extract-outline-e2e-") as tmp:
            root = Path(tmp)
            demo_pptx = root / "demo.pptx"
            roundtrip_json = root / "roundtrip.json"
            rebuilt_pptx = root / "rebuilt.pptx"
            rebuilt_qa = root / "rebuilt-qa"

            # 1. Build examples/outline.json -> demo.pptx
            subprocess.run(
                [
                    "node",
                    str(ROOT / "scripts" / "build_deck_pptxgenjs.js"),
                    "--outline", str(ROOT / "examples" / "outline.json"),
                    "--output", str(demo_pptx),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=True,
            )

            # 2. Extract rebuildable outline from skill-generated PPTX
            subprocess.run(
                [
                    sys.executable,
                    str(PRESENT),
                    "extract-outline",
                    "--input", str(demo_pptx),
                    "--format", "outline",
                    "--output", str(roundtrip_json),
                ],
                cwd=tmp,
                capture_output=True,
                text=True,
                check=True,
            )
            extracted = json.loads(roundtrip_json.read_text(encoding="utf-8"))
            slides = extracted["slides"]
            self.assertEqual(len(slides), 7)
            self.assertEqual(slides[0]["type"], "title")
            self.assertEqual(
                slides[0]["subtitle"],
                "Cooling centers, charging stations, and filtered air for the hot week",
            )
            self.assertEqual(slides[1]["type"], "section")
            self.assertEqual(slides[1]["title"], "Why Libraries")
            self.assertEqual(slides[1]["subtitle"], "Already trusted, distributed, and free to enter")
            self.assertEqual(slides[2]["variant"], "table")
            self.assertNotIn("interpretation", slides[2])
            self.assertEqual(slides[2]["sources"], ["Illustrative civic heat-action example"])
            self.assertEqual(slides[3]["variant"], "standard")
            self.assertIn("Train staff on heat-illness recognition.", slides[3]["bullets"])
            self.assertEqual(len(slides[3]["bullets"]), 4)
            self.assertEqual(slides[4]["variant"], "timeline")
            self.assertEqual(len(slides[4]["milestones"]), 4)
            self.assertEqual(slides[4]["milestones"][3]["label"], "Wk 6")
            self.assertEqual(slides[5]["variant"], "table")
            self.assertEqual(
                slides[5]["interpretation"],
                "Pre-positioning is a procurement question solved months early, not a crisis decision.",
            )
            self.assertEqual(slides[6]["type"], "section")
            self.assertEqual(slides[6]["title"], "What It Costs")

            # 3. Validate extracted outline cleanly
            val = subprocess.run(
                [sys.executable, str(PRESENT), "validate", "--outline", str(roundtrip_json), "--strict", "--json"],
                cwd=tmp,
                capture_output=True,
                text=True,
            )
            self.assertEqual(val.returncode, 0, val.stdout + val.stderr)
            self.assertEqual(json.loads(val.stdout)["error_count"], 0)
            self.assertEqual(json.loads(val.stdout)["warning_count"], 0)

            # 4. Full finalize --skip-render must pass QA with zero warnings
            fin = subprocess.run(
                [
                    sys.executable,
                    str(PRESENT),
                    "finalize",
                    "--outline", str(roundtrip_json),
                    "--output", str(rebuilt_pptx),
                    "--qa-dir", str(rebuilt_qa),
                    "--skip-render",
                ],
                cwd=tmp,
                capture_output=True,
                text=True,
            )
            self.assertEqual(fin.returncode, 0, fin.stdout + fin.stderr)
            receipt = json.loads((rebuilt_qa / "finalize_receipt.json").read_text(encoding="utf-8"))
            self.assertTrue(receipt["passed"])
            self.assertEqual(receipt["render_status"], "skipped")

    def test_extract_outline_legacy_json_and_markdown_remain_compatible(self) -> None:
        with tempfile.TemporaryDirectory(prefix="extract-outline-legacy-") as tmp:
            src_pptx = Path(tmp) / "source.pptx"
            _make_sample_pptx(src_pptx)

            raw_json = subprocess.run(
                [sys.executable, str(PY_RUNTIME), str(ROOT / "scripts" / "extract_outline.py"), "--input", str(src_pptx), "--format", "json"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=True,
            )
            parsed = json.loads(raw_json.stdout)
            self.assertEqual(parsed["slide_count"], 4)
            self.assertEqual(parsed["slides"][0]["title"], "Cool-Roof Pilot Evaluation")

            raw_md = subprocess.run(
                [sys.executable, str(PY_RUNTIME), str(ROOT / "scripts" / "extract_outline.py"), "--input", str(src_pptx), "--format", "markdown"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("# Deck Outline", raw_md.stdout)
            self.assertIn("Cool-Roof Pilot Evaluation", raw_md.stdout)

    def test_extract_pptx_style_floors_and_audition_preview_command(self) -> None:
        with tempfile.TemporaryDirectory(prefix="extract-style-check-") as tmp:
            root = Path(tmp)
            src_pptx = root / "source.pptx"
            report_path = root / "style_report.json"
            md_path = root / "style_report.md"
            fragment_path = root / "fragment.json"
            _make_sample_pptx(src_pptx)

            run = subprocess.run(
                [
                    sys.executable,
                    str(PRESENT),
                    "extract-style",
                    "--input", str(src_pptx),
                    "--output", str(report_path),
                    "--markdown-report", str(md_path),
                    "--design-brief-fragment", str(fragment_path),
                ],
                cwd=tmp,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(run.returncode, 0)
            fragment = json.loads(fragment_path.read_text(encoding="utf-8"))
            rc = fragment["readability_contract"]
            self.assertGreaterEqual(rc["min_title_pt"], 28)
            self.assertGreaterEqual(rc["min_body_pt"], 16)
            self.assertEqual(rc["min_support_pt"], 13)
            self.assertEqual(rc["min_caption_pt"], 9)
            self.assertEqual(rc["min_footer_pt"], 9)
            self.assertEqual(rc["min_metadata_pt"], 9)
            self.assertGreaterEqual(rc["footer_min_pt"], 9.0)

            report = json.loads(report_path.read_text(encoding="utf-8"))
            audition_cmd = " ".join(report["preview_commands"]["audition"])
            self.assertIn("scripts/present.py audition", audition_cmd)
            self.assertIn("build_header_variant_gallery.py", " ".join(report["preview_commands"]["fast"]))
            md = md_path.read_text(encoding="utf-8")
            self.assertIn("present.py audition", md)


if __name__ == "__main__":
    unittest.main()
