#!/usr/bin/env python3
"""Extract slide titles, body bullets, tables, notes, or a rebuildable outline.json from a PPTX."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.enum.chart import XL_CHART_TYPE
from pptx.oxml.ns import nsmap

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from taste_grammar_catalog import PRESET_TO_GRAMMAR  # noqa: E402


EMU_PER_INCH = 914400.0
PAGE_NUM_RE = re.compile(r"^\s*(?:\d+|\d+\s*/\s*\d+|slide\s+\d+)\s*$", re.IGNORECASE)
INDEX_BADGE_RE = re.compile(r"^\d{1,2}$")
TABLE_ROW_COUNT_RE = re.compile(r"^\d+\s+rows?$", re.IGNORECASE)
AUTO_DETAIL_LABEL_RE = re.compile(r"^(?:detail|item|point|step|track|pillar)\s*\d+$", re.IGNORECASE)
SOURCE_PREFIX_RE = re.compile(r"^sources?\s*:\s*", re.IGNORECASE)

CHROME_LABELS = {
    "presentation",
    "section",
    "stage",
    "table index",
    "readout",
    "key takeaway",
    "takeaway",
    "summary",
    "evidence",
    "overview",
    "decision",
    "agenda",
    "index",
    "contents",
    "timeline",
}

CHART_TYPES = {
    XL_CHART_TYPE.BAR_CLUSTERED: ("bar", "bar"),
    XL_CHART_TYPE.COLUMN_CLUSTERED: ("bar", "col"),
    XL_CHART_TYPE.LINE: ("line", None),
    XL_CHART_TYPE.LINE_MARKERS: ("line", None),
}
CHART_NAMESPACES = nsmap("c")


def _shape_max_font_pt(shape: Any) -> float:
    best = 0.0
    if not getattr(shape, "has_text_frame", False):
        return best
    for paragraph in shape.text_frame.paragraphs:
        if paragraph.font and paragraph.font.size:
            best = max(best, float(paragraph.font.size.pt))
        for run in paragraph.runs:
            if run.font and run.font.size:
                best = max(best, float(run.font.size.pt))
    return best


def _merge_shape_paragraphs(shape: Any) -> list[str]:
    """Return logical lines from a shape, rejoining wrapped continuation lines."""
    if not getattr(shape, "has_text_frame", False):
        return []
    raw_paras = [" ".join(p.text.split()).strip() for p in shape.text_frame.paragraphs]
    raw_paras = [p for p in raw_paras if p]
    if not raw_paras:
        return []
    merged: list[str] = []
    for para in raw_paras:
        if merged and not re.search(r"[.!?:;)\]]$", merged[-1]) and para[0].islower():
            merged[-1] = f"{merged[-1]} {para}"
        else:
            merged.append(para)
    return merged


def _shape_text(shape: Any) -> str:
    return " ".join(_merge_shape_paragraphs(shape)).strip()


def _best_title_shape(slide: Any, slide_h_in: float) -> tuple[Any | None, str, float]:
    try:
        title_shape = slide.shapes.title
        if title_shape is not None and (title_shape.text or "").strip():
            return title_shape, " ".join(title_shape.text.split()).strip(), _shape_max_font_pt(title_shape)
    except Exception:
        pass

    best_shape = None
    best_text = ""
    best_font_pt = 0.0
    best_score = -1.0
    for shape in slide.shapes:
        if not getattr(shape, "has_text_frame", False):
            continue
        text = _shape_text(shape)
        if not text or PAGE_NUM_RE.match(text) or text.lower() in CHROME_LABELS:
            continue
        top_in = float(getattr(shape, "top", 0) or 0) / EMU_PER_INCH
        if top_in >= slide_h_in - 0.8:
            continue
        font_pt = _shape_max_font_pt(shape)
        score = font_pt * 1.5
        if top_in <= 2.2:
            score += 20.0
        if len(text) <= 140:
            score += 10.0
        else:
            score -= 15.0
        if score > best_score:
            best_score = score
            best_shape = shape
            best_text = text
            best_font_pt = font_pt
    return best_shape, best_text, best_font_pt


def _title_text(slide: Any, slide_h_in: float = 7.5) -> str:
    _, text, _ = _best_title_shape(slide, slide_h_in)
    return text


def _body_lines(slide: Any, title_text: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for shape in slide.shapes:
        if not hasattr(shape, "text_frame"):
            continue
        shape_text = (shape.text or "").strip()
        if shape_text and title_text and shape_text == title_text:
            continue
        frame = shape.text_frame
        for paragraph in frame.paragraphs:
            text = paragraph.text.strip()
            if not text:
                continue
            rows.append({"text": text, "level": int(getattr(paragraph, "level", 0))})
    return rows


def _extract_tables(slide: Any) -> list[dict[str, Any]]:
    tables: list[dict[str, Any]] = []
    for shape in slide.shapes:
        if not getattr(shape, "has_table", False):
            continue
        table = shape.table
        raw_rows: list[list[str]] = []
        for row in table.rows:
            cells = [" ".join(cell.text.split()).strip() for cell in row.cells]
            if any(cells):
                raw_rows.append(cells)
        if len(raw_rows) < 2:
            continue
        width = max(len(r) for r in raw_rows)
        if width < 1:
            continue
        headers = [
            raw_rows[0][i] if i < len(raw_rows[0]) and raw_rows[0][i] else f"Column {i + 1}"
            for i in range(width)
        ]
        body_rows = [
            [row[i] if i < len(row) else "" for i in range(width)]
            for row in raw_rows[1:]
        ]
        top_in = float(getattr(shape, "top", 0) or 0) / EMU_PER_INCH
        height_in = float(getattr(shape, "height", 0) or 0) / EMU_PER_INCH
        tables.append(
            {
                "headers": headers,
                "rows": body_rows,
                "_top": top_in,
                "_bottom": top_in + height_in,
            }
        )
    return tables


def _count_charts(shapes: Any) -> int:
    return sum(
        int(getattr(shape, "has_chart", False))
        + _count_charts(getattr(shape, "shapes", ()))
        for shape in shapes
    )


def _read_chart_points(cache: Any, points_path: str = "c:pt") -> list[str] | None:
    count = cache.find("c:ptCount", namespaces=CHART_NAMESPACES)
    points = cache.findall(points_path, namespaces=CHART_NAMESPACES)
    if count is None or count.get("val") != str(len(points)) or not points:
        return None
    indexed: dict[int, str] = {}
    for point in points:
        index = int(point.get("idx", "-1"))
        value = point.findtext("c:v", namespaces=CHART_NAMESPACES)
        if index in indexed or not value:
            return None
        indexed[index] = value
    if sorted(indexed) != list(range(len(points))):
        return None
    return [indexed[index] for index in range(len(points))]


def _read_chart_labels(series: Any) -> list[str] | None:
    string_caches = series.xpath("c:cat/c:strRef/c:strCache | c:cat/c:strLit")
    if len(string_caches) == 1:
        return _read_chart_points(string_caches[0])
    multi_level = series.xpath("c:cat/c:multiLvlStrRef/c:multiLvlStrCache")
    if len(multi_level) == 1 and len(multi_level[0].findall("c:lvl", namespaces=CHART_NAMESPACES)) == 1:
        return _read_chart_points(multi_level[0], "c:lvl/c:pt")
    return None


def _read_chart_name(series: Any) -> str:
    names = series.xpath("c:tx/c:v/text()")
    if not names:
        caches = series.xpath("c:tx/c:strRef/c:strCache")
        names = (_read_chart_points(caches[0]) or []) if len(caches) == 1 else []
    return names[0] if len(names) == 1 else ""


def _rebuildable_chart(
    slide: Any, title_shape: Any, chart_count: int, slide_height: float
) -> tuple[dict[str, Any] | None, str]:
    direct_charts = [shape for shape in slide.shapes if shape.has_chart]
    if chart_count != 1 or len(direct_charts) != 1 or title_shape is None:
        return None, "Only a titled slide with one ungrouped chart is supported."

    chart_shape = direct_charts[0]
    for shape in slide.shapes:
        if shape._element is title_shape._element or shape._element is chart_shape._element:
            continue
        if shape.has_text_frame and (
            not shape.text.strip() or shape.top / EMU_PER_INCH >= slide_height - 0.72
        ):
            continue
        return None, "The slide includes other content beside its chart."

    try:
        chart = chart_shape.chart
        if len(chart.plots) != 1:
            return None, "The chart type or plot combination is unsupported."
        chart_type_options = CHART_TYPES.get(chart.chart_type)
        if chart_type_options is None:
            return None, "The chart type or plot combination is unsupported."
        chart_type, bar_dir = chart_type_options
        stored_series = list(chart.series)
        ordered = {int(series._element.xpath("c:order/@val")[0]): series for series in stored_series}
        if not ordered or len(ordered) != len(stored_series) or sorted(ordered) != list(range(len(ordered))):
            return None, "The chart series order is ambiguous."

        categories = None
        series_payload = []
        for index in range(len(ordered)):
            series = ordered[index]
            element = series._element
            name = _read_chart_name(element)
            labels = _read_chart_labels(element)
            if not name or name != name.strip() or not labels or any(
                not label or label != label.strip() for label in labels
            ):
                return None, "The chart requires named series and complete, single-level text categories."
            if categories is not None and labels != categories:
                return None, "The series use different category labels or order."
            categories = labels
            caches = element.xpath("c:val/c:numRef/c:numCache | c:val/c:numLit")
            points = _read_chart_points(caches[0]) if len(caches) == 1 else None
            if points is None or len(points) != len(labels):
                return None, "The chart has missing numeric values or category positions."
            values = [float(point) for point in points]
            if not all(math.isfinite(value) for value in values):
                return None, "The chart contains non-finite numeric values."
            series_payload.append({"name": name, "values": values})
    except (AttributeError, IndexError, KeyError, NotImplementedError, TypeError, ValueError):
        return None, "The chart data could not be read from the PowerPoint chart cache."

    payload = {"type": chart_type, "categories": categories, "series": series_payload}
    if bar_dir:
        payload["options"] = {"barDir": bar_dir}
    return payload, ""


def _notes_text(slide: Any) -> str:
    if not getattr(slide, "has_notes_slide", False):
        return ""
    notes_frame = slide.notes_slide.notes_text_frame
    lines: list[str] = []
    for paragraph in notes_frame.paragraphs:
        text = paragraph.text.strip()
        if text:
            lines.append(text)
    return "\n".join(lines)


def _to_markdown(data: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Deck Outline")
    lines.append("")
    lines.append(f"- File: {data['file']}")
    lines.append(f"- Slides: {data['slide_count']}")
    lines.append("")

    for slide in data["slides"]:
        title = slide["title"] or "(No title)"
        lines.append(f"## Slide {slide['index']}: {title}")
        lines.append("")

        if slide["body"]:
            lines.append("Body:")
            for item in slide["body"]:
                prefix = "  " * int(item["level"])
                lines.append(f"- {prefix}{item['text']}")
        else:
            lines.append("Body: (empty)")

        if slide["notes"]:
            lines.append("")
            lines.append("Notes:")
            for note_line in slide["notes"].splitlines():
                lines.append(f"- {note_line}")

        lines.append("")

    return "\n".join(lines).strip() + "\n"


def _is_chrome_shape(
    text: str,
    lines: list[str],
    *,
    font_pt: float,
    width_in: float,
    table_headers: set[str],
) -> bool:
    cleaned = text.strip()
    lower = cleaned.lower()
    if not cleaned or PAGE_NUM_RE.match(cleaned):
        return True
    if INDEX_BADGE_RE.match(cleaned) and width_in <= 1.5:
        return True
    if lower in CHROME_LABELS and width_in <= 4.0 and (font_pt == 0.0 or font_pt <= 16.5):
        return True
    if len(lines) == 1 and AUTO_DETAIL_LABEL_RE.match(cleaned):
        return True
    if table_headers and (font_pt == 0.0 or font_pt <= 10.5):
        if lines and TABLE_ROW_COUNT_RE.match(lines[0]):
            return True
        if all(line.lower() in table_headers or TABLE_ROW_COUNT_RE.match(line) for line in lines):
            return True
    if font_pt > 0 and font_pt <= 9.5 and len(cleaned) <= 24 and cleaned.isupper():
        return True
    return False


def _detect_timeline_milestones(blocks: list[dict[str, Any]]) -> list[dict[str, str]] | None:
    """Detect 3 to 5 vertically stacked columns representing timeline milestones."""
    if len(blocks) < 6 or len(blocks) > 15:
        return None
    columns: list[list[dict[str, Any]]] = []
    for block in sorted(blocks, key=lambda item: (item["left"], item["top"])):
        placed = False
        for col in columns:
            if abs(col[0]["left"] - block["left"]) <= 0.35:
                col.append(block)
                placed = True
                break
        if not placed:
            columns.append([block])
    if not (3 <= len(columns) <= 5):
        return None
    if not all(len(col) == 3 for col in columns):
        return None
    milestones: list[dict[str, str]] = []
    for col in columns:
        col_sorted = sorted(col, key=lambda item: item["top"])
        label = col_sorted[0]["text"]
        heading = col_sorted[1]["text"]
        body = col_sorted[2]["text"]
        if len(label) > 36 or len(heading) > 80:
            return None
        milestones.append({"label": label, "title": heading, "body": body})
    return milestones


def _split_footer_and_sources(footer_parts: list[str]) -> tuple[str, list[str]]:
    sources: list[str] = []
    footers: list[str] = []
    for part in dict.fromkeys(footer_parts):
        if SOURCE_PREFIX_RE.match(part):
            cleaned = SOURCE_PREFIX_RE.sub("", part).strip()
            if cleaned:
                sources.append(cleaned)
        else:
            footers.append(part)
    footer = " | ".join(footers)[:180]
    return footer, sources


def extract_rebuildable_outline(
    presentation: Presentation,
    *,
    fallback_title: str = "Extracted Presentation",
    style_preset: str = "executive-clinical",
) -> dict[str, Any]:
    preset = style_preset if style_preset in PRESET_TO_GRAMMAR else "executive-clinical"
    grammar = PRESET_TO_GRAMMAR[preset]
    slide_w_in = float(presentation.slide_width) / EMU_PER_INCH
    slide_h_in = float(presentation.slide_height) / EMU_PER_INCH
    outline_slides: list[dict[str, Any]] = []
    extraction_warnings: list[dict[str, Any]] = []
    deck_title = fallback_title

    for idx, slide in enumerate(presentation.slides, start=1):
        title_shape, title, title_font_pt = _best_title_shape(slide, slide_h_in)
        chart_count = _count_charts(slide.shapes)
        chart_payload = None
        if chart_count:
            chart_payload, warning = _rebuildable_chart(slide, title_shape, chart_count, slide_h_in)
            if warning:
                extraction_warnings.append(
                    {
                        "slide_index": idx,
                        "code": "native_charts_omitted",
                        "message": (
                            f"Native charts omitted ({chart_count}). {warning} "
                            "Recover their labels and values from the source PPTX before rebuilding."
                        ),
                    }
                )
        tables = _extract_tables(slide)
        table_headers = {
            header.strip().lower()
            for tbl in tables
            for header in tbl["headers"]
            if header.strip()
        }
        notes = _notes_text(slide)

        saw_section_kicker = False
        body_blocks: list[dict[str, Any]] = []
        footer_parts: list[str] = []

        for shape in slide.shapes:
            if shape is title_shape or getattr(shape, "has_table", False):
                continue
            if not getattr(shape, "has_text_frame", False):
                continue
            lines = _merge_shape_paragraphs(shape)
            if not lines:
                continue
            joined = " ".join(lines).strip()
            if title and joined == title:
                continue
            top_in = float(getattr(shape, "top", 0) or 0) / EMU_PER_INCH
            left_in = float(getattr(shape, "left", 0) or 0) / EMU_PER_INCH
            width_in = float(getattr(shape, "width", 0) or 0) / EMU_PER_INCH
            height_in = float(getattr(shape, "height", 0) or 0) / EMU_PER_INCH
            font_pt = _shape_max_font_pt(shape)

            if joined.lower() == "section" and (font_pt == 0.0 or font_pt <= 12.0):
                saw_section_kicker = True
                continue
            if top_in >= slide_h_in - 0.72:
                for line in lines:
                    if not PAGE_NUM_RE.match(line):
                        footer_parts.append(line)
                continue
            if _is_chrome_shape(joined, lines, font_pt=font_pt, width_in=width_in, table_headers=table_headers):
                continue
            body_blocks.append(
                {
                    "top": top_in,
                    "left": left_in,
                    "width": width_in,
                    "height": height_in,
                    "font_pt": font_pt,
                    "lines": lines,
                    "text": joined,
                }
            )

        body_blocks.sort(key=lambda item: (round(item["top"], 2), round(item["left"], 2)))
        footer, sources = _split_footer_and_sources(footer_parts)

        if chart_payload is not None:
            if idx == 1:
                deck_title = title
            outline_slides.append({
                "slide_id": f"slide-{idx}",
                "type": "content",
                "role": "chart",
                "variant": "chart",
                "title": title,
                "chart": chart_payload,
                **({"sources": sources} if sources else {}),
                **({"footer": footer} if footer else {}),
                **({"notes": notes} if notes else {}),
            })
            continue

        # Slide 1: Cover slide.
        if idx == 1:
            deck_title = title or fallback_title
            slide_obj: dict[str, Any] = {
                "slide_id": f"slide-{idx}",
                "type": "title",
                "role": "title",
                "title": deck_title,
            }
            if body_blocks:
                best_sub = max(body_blocks, key=lambda item: (item["font_pt"], len(item["text"])))
                slide_obj["subtitle"] = best_sub["text"][:160]
            if notes:
                slide_obj["notes"] = notes
            outline_slides.append(slide_obj)
            continue

        # Table slides.
        if tables:
            primary_table = tables[0]
            table_payload = {"headers": primary_table["headers"], "rows": primary_table["rows"]}
            slide_obj = {
                "slide_id": f"slide-{idx}",
                "type": "content",
                "role": "table",
                "variant": "table",
                "title": title or f"Slide {idx}",
                "table": table_payload,
            }
            above = [b for b in body_blocks if b["top"] < primary_table["_top"] and (b["font_pt"] == 0.0 or b["font_pt"] >= 11.0)]
            below = [b for b in body_blocks if b["top"] >= primary_table["_bottom"] - 0.15 and (b["font_pt"] == 0.0 or b["font_pt"] >= 11.0)]
            if above:
                slide_obj["subtitle"] = above[0]["text"][:140]
            if below:
                slide_obj["interpretation"] = max(below, key=lambda item: len(item["text"]))["text"][:220]
            if sources:
                slide_obj["sources"] = sources
            if footer:
                slide_obj["footer"] = footer
            if notes:
                slide_obj["notes"] = notes
            outline_slides.append(slide_obj)
            continue

        # Section divider slides.
        if saw_section_kicker or not body_blocks or (
            len(body_blocks) == 1
            and len(body_blocks[0]["lines"]) == 1
            and len(body_blocks[0]["text"]) <= 140
            and (title_font_pt == 0.0 or title_font_pt >= 28.0)
        ):
            slide_obj = {
                "slide_id": f"slide-{idx}",
                "type": "section",
                "role": "section",
                "title": title or f"Section {idx}",
            }
            if body_blocks:
                best_sub = max(body_blocks, key=lambda item: (item["font_pt"], len(item["text"])))
                slide_obj["subtitle"] = best_sub["text"][:140]
            if notes:
                slide_obj["notes"] = notes
            outline_slides.append(slide_obj)
            continue

        # Identify subtitle block near the top of content slides.
        subtitle = ""
        remaining_blocks = list(body_blocks)
        if remaining_blocks:
            first = remaining_blocks[0]
            if (
                first["top"] <= 1.25
                and first["width"] >= slide_w_in * 0.45
                and len(first["lines"]) == 1
                and len(first["text"]) <= 120
                and len(remaining_blocks) >= 2
            ):
                subtitle = first["text"]
                remaining_blocks = remaining_blocks[1:]

        # Timeline slide reconstruction.
        milestones = _detect_timeline_milestones(remaining_blocks)
        if milestones:
            slide_obj = {
                "slide_id": f"slide-{idx}",
                "type": "content",
                "role": "evidence",
                "variant": "timeline",
                "title": title or f"Slide {idx}",
                "milestones": milestones,
            }
            if subtitle:
                slide_obj["subtitle"] = subtitle
            if sources:
                slide_obj["sources"] = sources
            if footer:
                slide_obj["footer"] = footer
            if notes:
                slide_obj["notes"] = notes
            outline_slides.append(slide_obj)
            continue

        # Standard bullet content slide.
        bullets: list[str] = []
        seen: set[str] = set()
        for block in remaining_blocks:
            for line in block["lines"]:
                if line not in seen:
                    seen.add(line)
                    bullets.append(line)

        slide_obj = {
            "slide_id": f"slide-{idx}",
            "type": "content",
            "role": "decision" if len(bullets) <= 5 else "evidence",
            "variant": "standard",
            "title": title or f"Slide {idx}",
            "bullets": bullets,
        }
        if subtitle:
            slide_obj["subtitle"] = subtitle
        if sources:
            slide_obj["sources"] = sources
        if footer:
            slide_obj["footer"] = footer
        if notes:
            slide_obj["notes"] = notes
        outline_slides.append(slide_obj)

    outline = {
        "title": deck_title,
        "deck_style": {
            "style_preset": preset,
            "composition_grammar": grammar,
            "font_pair": "clean_modern_v1",
            "readability_contract": {
                "min_title_pt": 28,
                "min_body_pt": 16,
                "min_support_pt": 13,
                "min_caption_pt": 9,
                "min_footer_pt": 9,
                "min_metadata_pt": 9,
                "max_title_lines": 2,
            },
        },
        "slides": outline_slides,
    }
    if extraction_warnings:
        outline["extraction_warnings"] = extraction_warnings
    return outline


def _args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract an outline from a .pptx file.")
    parser.add_argument("--input", required=True, help="Input .pptx path")
    parser.add_argument(
        "--format",
        choices=["markdown", "json", "outline"],
        default="markdown",
        help="Output format: markdown, raw json dump, or rebuildable outline.json",
    )
    parser.add_argument(
        "--style-preset",
        default="executive-clinical",
        help="Style preset for --format outline (default: executive-clinical).",
    )
    parser.add_argument("--output", help="Optional output file path")
    return parser.parse_args()


def main() -> int:
    args = _args()
    input_path = Path(args.input).expanduser().resolve()
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    presentation = Presentation(str(input_path))
    slide_h_in = float(presentation.slide_height) / EMU_PER_INCH

    if args.format == "outline":
        fallback_title = input_path.stem.replace("_", " ").replace("-", " ").strip().title() or "Extracted Presentation"
        outline = extract_rebuildable_outline(
            presentation,
            fallback_title=fallback_title,
            style_preset=str(args.style_preset or "executive-clinical").strip().lower(),
        )
        for warning in outline.get("extraction_warnings", []):
            print(f"Warning: slide {warning['slide_index']}: {warning['message']}", file=sys.stderr)
        content = json.dumps(outline, indent=2, ensure_ascii=False) + "\n"
    else:
        slides: list[dict[str, Any]] = []
        for idx, slide in enumerate(presentation.slides, start=1):
            title = _title_text(slide, slide_h_in)
            slides.append(
                {
                    "index": idx,
                    "title": title,
                    "body": _body_lines(slide, title),
                    "notes": _notes_text(slide),
                }
            )

        payload = {
            "file": str(input_path),
            "slide_count": len(slides),
            "slides": slides,
        }

        if args.format == "json":
            content = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        else:
            content = _to_markdown(payload)

    if args.output:
        output_path = Path(args.output).expanduser().resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(content, encoding="utf-8")
    else:
        print(content, end="")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # pragma: no cover - CLI error path
        print(f"Error: {exc}")
        raise SystemExit(1)
