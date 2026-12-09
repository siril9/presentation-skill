#!/usr/bin/env python3
"""Small, model-friendly front-door CLI for presentation-skill workflows."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from composition_grammar_catalog import (  # noqa: E402
    FALLBACK_ROLE_VARIANT_CANDIDATES,
    V2_ROLE_VARIANT_CANDIDATES,
    quick_deck_agent_brief,
    route_composition_grammars,
)
from deck_intake import build_deck_intake  # noqa: E402
from model_adaptive_workflow import PROFILE_ALIASES, PROFILE_HELP, write_agent_brief  # noqa: E402
from style_treatment_profiles import preset_treatment_profile  # noqa: E402
from taste_grammar_catalog import COMPOSITION_GRAMMARS, PRESET_TO_GRAMMAR  # noqa: E402


VALID_PRESETS = tuple(sorted(PRESET_TO_GRAMMAR))

VARIANT_SUMMARIES: dict[str, tuple[str, str]] = {
    "title": ("title, subtitle?, kicker?", "Opening cover slide"),
    "section": ("title, subtitle?", "Section divider"),
    "standard": ("bullets: [text]", "Focused argument or decision bullets"),
    "split": ("left_title?, bullets / right_title?, right_bullets", "Two-part narrative or context + takeaways"),
    "cards-2": ("cards: 2 x {title, body}", "Two balanced thematic pillars"),
    "cards-3": ("cards: 3 x {title, body}", "Three balanced pillars or tracks"),
    "timeline": ("milestones: 3-5 x {label, title, body}", "Phased schedule or rollout"),
    "stats": ("facts: 2-4 x {value, label, detail?}", "Compact numeric metric strip"),
    "kpi-hero": ("hero_value, hero_label, bullets?", "Single headline metric with context"),
    "comparison-2col": ("left: {title, bullets}, right: {title, bullets}", "Side-by-side option or before/after comparison"),
    "matrix": ("quadrants: 4 x {title, body}, summary_callout?", "2x2 tradeoff, risk, or portfolio matrix"),
    "chart": ("chart: {type, categories, series: [{name, values}]}", "Native editable PowerPoint bar/line/pie chart"),
    "table": ("table: {headers, rows, column_weights?}", "Native editable data or decision table"),
    "lab-run-results": ("tables: [{title?, headers, rows, cell_styles?}], interpretation?", "Scientific/QC result tables with semantic fills"),
    "image-sidebar": ("assets.hero_image, sidebar_sections: [{title, body}], caption?", "Figure or visual plate paired with measured interpretation rail"),
    "scientific-figure": ("figures: 1-4 x {path, label?, title?, caption?}, figure_layout, figure_frame", "Dominant multi-panel scientific figure plate"),
    "flow": ("flow_steps: 2-4 x {title, detail?} (or optional Mermaid)", "Native editable ordered method or pipeline"),
    "generated-image": ("assets.generated_image + metadata", "Optional full-focus generated visual slide"),
}


def _valid_style_preset(value: str) -> str:
    cleaned = str(value or "").strip().lower()
    if cleaned == "auto" or cleaned in PRESET_TO_GRAMMAR:
        return cleaned
    valid_list = ", ".join(("auto", *VALID_PRESETS))
    raise argparse.ArgumentTypeError(
        f"Unknown style preset {value!r}. Valid choices: {valid_list}. "
        "Run 'present.py catalog presets' for descriptions."
    )


def _resolve_path(path: Path) -> str:
    return str(path.expanduser().resolve())


def _run(script: str, arguments: list[str], *, suppress_stderr: bool = False) -> int:
    completed = subprocess.run(
        [sys.executable, str(SCRIPTS / "python_runtime.py"), str(SCRIPTS / script), *arguments],
        cwd=ROOT,
        stderr=subprocess.DEVNULL if suppress_stderr else None,
        check=False,
    )
    return int(completed.returncode)


def _write_or_print(payload: dict[str, Any], output: Path | None, *, pretty: bool = False) -> None:
    if pretty:
        encoded = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    else:
        # Compact output saves agent context by default; pass --pretty for terminal reading.
        encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"
    if output is None:
        print(encoded, end="")
        return
    destination = output.expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(encoded, encoding="utf-8")
    print(destination)


def _catalog_payload() -> dict[str, Any]:
    presets = []
    for preset_name in VALID_PRESETS:
        profile = preset_treatment_profile(preset_name)
        best_for = profile.get("best_for")
        best_for_list = [str(item) for item in best_for] if isinstance(best_for, list) else []
        presets.append(
            {
                "name": preset_name,
                "grammar_id": PRESET_TO_GRAMMAR[preset_name],
                "family": str(profile.get("family") or ""),
                "background_system": str(profile.get("background_system") or ""),
                "best_for": best_for_list[:5],
            }
        )

    grammars = []
    for grammar_id, spec in sorted(COMPOSITION_GRAMMARS.items()):
        reading_path = [str(item) for item in (spec.get("reading_path") or [])]
        grammars.append(
            {
                "grammar_id": grammar_id,
                "lane": str(spec.get("lane") or ""),
                "style_presets": [str(item) for item in (spec.get("style_presets") or [])],
                "reading_path": reading_path,
                "description": str(spec.get("description") or ""),
            }
        )

    role_map: dict[str, list[str]] = {}
    fallback_set: set[str] = set()
    for role, items in V2_ROLE_VARIANT_CANDIDATES.items():
        for variant in items:
            role_map.setdefault(variant, [])
            if role not in role_map[variant]:
                role_map[variant].append(role)
    for role, items in FALLBACK_ROLE_VARIANT_CANDIDATES.items():
        for variant in items:
            fallback_set.add(variant)
            role_map.setdefault(variant, [])
            if role not in role_map[variant]:
                role_map[variant].append(role)

    ordered_variants = [
        "standard",
        "split",
        "cards-2",
        "cards-3",
        "timeline",
        "stats",
        "kpi-hero",
        "comparison-2col",
        "matrix",
        "chart",
        "table",
        "lab-run-results",
        "image-sidebar",
        "scientific-figure",
        "flow",
        "generated-image",
    ]
    variants = []
    for variant in ordered_variants:
        fields, summary = VARIANT_SUMMARIES.get(variant, ("", ""))
        variants.append(
            {
                "variant": variant,
                "kind": "content",
                "roles": role_map.get(variant, ["evidence"]),
                "geometry_mode": "v2-role" if variant not in fallback_set else "supported-fallback",
                "fields": fields,
                "summary": summary,
            }
        )
    structural_types = [
        {
            "variant": slide_type,
            "kind": "structural",
            "roles": [slide_type],
            "geometry_mode": "v2-role",
            "fields": VARIANT_SUMMARIES[slide_type][0],
            "summary": VARIANT_SUMMARIES[slide_type][1],
        }
        for slide_type in ("title", "section")
    ]
    return {
        "counts": {
            "presets": len(presets),
            "grammars": len(grammars),
            "content_variants": len(variants),
            "structural_slide_types": len(structural_types),
        },
        "presets": presets,
        "grammars": grammars,
        "variants": variants,
        "structural_slide_types": structural_types,
    }


def _print_table(headers: list[str], rows: list[list[str]]) -> None:
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))
    fmt = "  ".join(f"{{:<{width}}}" for width in widths)
    print(fmt.format(*headers))
    print(fmt.format(*["-" * width for width in widths]))
    for row in rows:
        print(fmt.format(*row))


def _catalog(args: argparse.Namespace) -> int:
    data = _catalog_payload()
    kind = args.kind
    if args.json:
        if kind == "presets":
            payload: dict[str, Any] = {"count": len(data["presets"]), "presets": data["presets"]}
        elif kind == "grammars":
            payload = {"count": len(data["grammars"]), "grammars": data["grammars"]}
        elif kind == "variants":
            payload = {
                "count": len(data["variants"]),
                "variants": data["variants"],
                "structural_slide_types": data["structural_slide_types"],
            }
        else:
            payload = data
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    sections: list[str] = ["presets", "grammars", "variants"] if kind == "all" else [kind]
    for idx, section in enumerate(sections):
        if idx > 0:
            print()
        if section == "presets":
            print(f"Style Presets ({len(data['presets'])})")
            _print_table(
                ["Preset", "Grammar", "Background", "Family"],
                [
                    [item["name"], item["grammar_id"], item["background_system"], item["family"]]
                    for item in data["presets"]
                ],
            )
        elif section == "grammars":
            print(f"Composition Grammars ({len(data['grammars'])})")
            _print_table(
                ["Grammar", "Presets", "Reading Path"],
                [
                    [
                        item["grammar_id"],
                        ", ".join(item["style_presets"]),
                        " -> ".join(item["reading_path"][:4]),
                    ]
                    for item in data["grammars"]
                ],
            )
        elif section == "variants":
            print(f"Content Variants ({len(data['variants'])}) + Structural Types (title, section)")
            _print_table(
                ["Variant", "Roles", "Summary"],
                [
                    [item["variant"], ", ".join(item["roles"]), item["summary"]]
                    for item in data["variants"]
                ],
            )
    return 0


def _brief(args: argparse.Namespace) -> int:
    style = "" if args.style_preset == "auto" else args.style_preset
    route = route_composition_grammars(
        topic=args.topic,
        user_prompt=args.prompt,
        style_preset=style,
        limit=3,
        intake_answers=args.answers,
    )
    brief = quick_deck_agent_brief(
        route,
        slide_count=max(3, min(30, args.slides)),
        agent_profile=args.profile,
        intake_answers=args.answers,
        remaining_percent=args.remaining_percent,
        current_model=args.current_model,
        available_models=args.available_models,
    )
    _write_or_print(brief, args.output, pretty=bool(args.pretty))
    return 0


def _init(args: argparse.Namespace) -> int:
    command = [
        "--workspace", _resolve_path(args.workspace),
        "--title", args.title,
        "--style-preset", args.style_preset,
        "--agent-profile", args.profile,
    ]
    if args.prompt:
        command.extend(["--user-prompt", args.prompt])
    if args.reference_pptx:
        command.extend(["--reference-pptx", _resolve_path(args.reference_pptx)])
    if args.source_outline:
        command.extend(["--source-outline", _resolve_path(args.source_outline)])
    if args.followup_edit:
        command.append("--followup-edit")
    if args.audit_packet:
        command.append("--emit-start-packet")
    else:
        command.append("--skip-start-packet")
    if args.overwrite:
        command.append("--overwrite")
    result = _run("init_deck_workspace.py", command)
    if result == 0 and not args.audit_packet:
        from emit_deck_start_packet import build_packet

        workspace = args.workspace.expanduser().resolve()
        prompt = args.prompt.strip() or args.title
        # Keep the audit packet transient; lean init still needs its model handoff.
        _, markdown_path, _ = write_agent_brief(
            packet=build_packet(workspace=workspace, user_prompt=prompt, mode="agent"),
            workspace=workspace,
            user_prompt=prompt,
            requested_profile=args.profile,
        )
        print(f"Agent brief: {markdown_path}")
    return result


def _build(args: argparse.Namespace) -> int:
    command = [
        "--workspace", _resolve_path(args.workspace),
        "--qa",
        "--overwrite",
    ]
    if args.draft:
        command.extend(
            [
                "--skip-render",
                "--fail-on-planning-warnings",
                "--fail-on-whitespace-warnings",
            ]
        )
    else:
        command.extend(
            [
                "--visual-review",
                "--fail-on-visual-review-warnings",
                "--fail-on-planning-warnings",
                "--fail-on-whitespace-warnings",
            ]
        )
        if args.skip_render:
            command.append("--skip-render")
    accessibility = (not args.draft) if args.accessibility is None else bool(args.accessibility)
    if accessibility:
        command.append("--accessibility")
    if args.scaffold_data_artifacts:
        command.append("--scaffold-data-artifacts")
    for data_path in args.data_path or []:
        command.extend(["--data-path", _resolve_path(data_path)])
    if args.auto_bind_artifacts:
        command.append("--auto-bind-artifacts")
    if args.visual_review_receipt:
        command.extend(["--visual-review-receipt", _resolve_path(args.visual_review_receipt)])
    return _run("build_workspace.py", command)


def _finalize(args: argparse.Namespace) -> int:
    command = [
        "--outline", _resolve_path(args.outline),
        "--output", _resolve_path(args.output),
        "--style-preset", args.style_preset,
    ]
    if args.qa_dir:
        command.extend(["--qa-dir", _resolve_path(args.qa_dir)])
    if args.asset_root:
        command.extend(["--asset-root", _resolve_path(args.asset_root)])
    if args.render_cache_dir:
        command.extend(["--render-cache-dir", _resolve_path(args.render_cache_dir)])
    if args.no_render_cache:
        command.append("--no-render-cache")
    if args.skip_render:
        command.append("--skip-render")
    return _run("finalize_quick_deck.py", command)


def _doctor(args: argparse.Namespace) -> int:
    command: list[str] = []
    if args.bootstrap:
        command.append("--bootstrap")
    if args.json:
        command.append("--json")
    if args.require_render:
        command.append("--require-render")
    return _run("runtime_doctor.py", command)


def _validate(args: argparse.Namespace) -> int:
    command = ["--outline", _resolve_path(args.outline)]
    if args.asset_root:
        command.extend(["--asset-root", _resolve_path(args.asset_root)])
    if args.design_brief:
        command.extend(["--design-brief", _resolve_path(args.design_brief)])
    if args.strict:
        command.append("--strict")
    return _run("preflight.py", command, suppress_stderr=bool(args.json))


def _qa(args: argparse.Namespace) -> int:
    pptx_path = args.pptx.expanduser().resolve()
    out_dir = (
        args.out_dir.expanduser().resolve()
        if args.out_dir
        else pptx_path.parent / f"{pptx_path.stem}-qa"
    )
    command = [
        "--input", str(pptx_path),
        "--outdir", str(out_dir),
        "--strict-geometry",
        "--skip-manual-review",
    ]
    if args.style_preset and args.style_preset != "auto":
        command.extend(["--style-preset", args.style_preset])
    if args.outline:
        command.extend(["--outline", _resolve_path(args.outline)])
    if args.skip_render:
        command.append("--skip-render")
    if args.accessibility:
        command.append("--accessibility")
    if args.strict_accessibility:
        command.append("--strict-accessibility")
    if args.run_visual_review:
        command.append("--run-visual-review")
    if args.report:
        command.extend(["--report", _resolve_path(args.report)])
    return _run("qa_gate.py", command)


def _inspect(args: argparse.Namespace) -> int:
    input_path = _resolve_path(args.input)
    if args.output:
        return _run("reference_deck.py", ["inspect", "--input", input_path, "--output", _resolve_path(args.output)])
    with tempfile.TemporaryDirectory(prefix="present-inspect-") as tmp:
        manifest_path = Path(tmp) / "manifest.json"
        completed = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "python_runtime.py"),
                str(SCRIPTS / "reference_deck.py"),
                "inspect",
                "--input",
                input_path,
                "--output",
                str(manifest_path),
            ],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            if completed.stderr:
                print(completed.stderr, file=sys.stderr, end="")
            elif completed.stdout:
                print(completed.stdout, file=sys.stderr, end="")
            return int(completed.returncode)
        print(manifest_path.read_text(encoding="utf-8"), end="")
        return 0


def _patch(args: argparse.Namespace) -> int:
    command = [
        "patch",
        "--input", _resolve_path(args.input),
        "--plan", _resolve_path(args.patch),
        "--output", _resolve_path(args.output),
    ]
    if args.report:
        command.extend(["--report", _resolve_path(args.report)])
    return _run("reference_deck.py", command)


def _extract_outline(args: argparse.Namespace) -> int:
    command = [
        "--input", _resolve_path(args.input),
        "--format", args.format,
    ]
    if args.output:
        command.extend(["--output", _resolve_path(args.output)])
    if args.style_preset and args.style_preset != "auto":
        command.extend(["--style-preset", args.style_preset])
    return _run("extract_outline.py", command)


def _extract_style(args: argparse.Namespace) -> int:
    command: list[str] = []
    for raw in args.input:
        command.extend(["--input", _resolve_path(raw)])
    if args.recursive:
        command.append("--recursive")
    if args.output:
        command.extend(["--report", _resolve_path(args.output)])
    if args.markdown_report:
        command.extend(["--markdown-report", _resolve_path(args.markdown_report)])
    if args.design_brief_fragment:
        command.extend(["--design-brief-fragment", _resolve_path(args.design_brief_fragment)])
    if args.label:
        command.extend(["--label", args.label])
    return _run("extract_pptx_style.py", command)


def _scaffold_data(args: argparse.Namespace) -> int:
    command = ["--workspace", _resolve_path(args.workspace)]
    for raw in args.data_path or []:
        command.extend(["--data-path", _resolve_path(raw)])
    if args.run:
        command.append("--run")
    if args.bind_outline:
        command.append("--bind-outline")
    if args.overwrite:
        command.append("--overwrite")
    if args.report:
        command.extend(["--report", _resolve_path(args.report)])
    return _run("scaffold_figure_artifacts.py", command)


def _audition(args: argparse.Namespace) -> int:
    command = [
        "--outline", _resolve_path(args.outline),
        "--outdir", _resolve_path(args.outdir),
    ]
    if args.presets:
        command.extend(["--presets", *args.presets])
    return _run("audition_styles.py", command)


def _intake(args: argparse.Namespace) -> int:
    _write_or_print(
        build_deck_intake(
            args.prompt,
            answers=args.answers,
            remaining_percent=args.remaining_percent,
            current_model=args.current_model,
            available_models=args.available_models,
        ),
        args.output,
        pretty=bool(args.pretty),
    )
    return 0


def _answers_json(value: str) -> dict[str, str]:
    try:
        answers = json.loads(value)
        build_deck_intake("", answers=answers)
        if not isinstance(answers, dict):
            raise ValueError("answers must be a JSON object")
    except (ValueError, TypeError) as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc
    return answers


def _add_intake_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--answers", type=_answers_json, help="JSON object: audience, purpose, evidence, style (text answers).")
    parser.add_argument("--remaining-percent", type=float, help="Caller-reported account usage remaining; omit when unknown. No lookup is performed.")
    parser.add_argument("--current-model", help="Caller-reported model; never changed by this command.")
    parser.add_argument("--available-models", nargs="+", help="Caller-confirmed available model names; no availability is inferred.")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Route, initialize, build, validate, inspect, and finalize reproducible editable PowerPoint decks."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    doctor = commands.add_parser("doctor", help="Check Python, Node.js, and optional render dependencies.")
    doctor.add_argument("--bootstrap", action="store_true", help="Create .venv and install pinned Python packages.")
    doctor.add_argument("--json", action="store_true", help="Emit machine-readable runtime readiness JSON.")
    doctor.add_argument("--require-render", action="store_true", help="Fail if optional LibreOffice/Poppler render tools are missing.")
    doctor.set_defaults(handler=_doctor)

    catalog = commands.add_parser("catalog", help="List available style presets, composition grammars, and slide variants.")
    catalog.add_argument("kind", nargs="?", choices=("all", "presets", "grammars", "variants"), default="all")
    catalog.add_argument("--json", action="store_true", help="Emit catalog data as JSON.")
    catalog.set_defaults(handler=_catalog)

    validate = commands.add_parser("validate", help="Run fast static preflight checks on an outline.json.")
    validate.add_argument("--outline", type=Path, required=True)
    validate.add_argument("--asset-root", type=Path)
    validate.add_argument("--design-brief", type=Path)
    validate.add_argument("--strict", action="store_true", help="Treat preflight errors as blocking.")
    validate.add_argument("--json", action="store_true", help="Emit JSON only (suppress human summary on stderr).")
    validate.set_defaults(handler=_validate)

    brief = commands.add_parser("brief", help="Emit a compact model-ready quick-deck brief.")
    brief.add_argument("--topic", required=True)
    brief.add_argument("--prompt", default="")
    brief.add_argument("--slides", type=int, default=7)
    brief.add_argument("--style-preset", type=_valid_style_preset, default="auto")
    brief.add_argument(
        "--profile",
        choices=sorted(PROFILE_ALIASES),
        default="auto",
        help=PROFILE_HELP,
    )
    brief.add_argument("--output", type=Path)
    brief.add_argument("--pretty", action="store_true", help="Pretty-print JSON output for terminal reading.")
    _add_intake_options(brief)
    brief.set_defaults(handler=_brief)

    init = commands.add_parser("init", help="Create a rebuildable deck workspace.")
    init.add_argument("--workspace", type=Path, required=True)
    init.add_argument("--title", required=True)
    init.add_argument("--prompt", default="")
    init.add_argument("--style-preset", type=_valid_style_preset, default="auto")
    init.add_argument(
        "--profile",
        choices=sorted(PROFILE_ALIASES),
        default="auto",
        help=PROFILE_HELP,
    )
    init.add_argument("--reference-pptx", type=Path, help="Optional reference PPTX to inspect into the workspace.")
    init.add_argument("--source-outline", type=Path, help="Optional outline.json to copy into the workspace.")
    init.add_argument("--followup-edit", action="store_true", help="Acknowledge sourcing from an existing deck workspace.")
    init.add_argument("--overwrite", action="store_true")
    init.add_argument(
        "--audit-packet",
        action="store_true",
        help="Also persist the full deck-start audit/recovery packet.",
    )
    init.set_defaults(handler=_init)

    build = commands.add_parser("build", help="Build and verify a saved workspace.")
    build.add_argument("--workspace", type=Path, required=True)
    build.add_argument("--draft", action="store_true", help="Run source/static QA without rendering.")
    build.add_argument("--skip-render", action="store_true", help="Skip LibreOffice/Poppler slide rendering.")
    build.add_argument(
        "--accessibility",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Run deterministic accessibility QA (enabled by default for non-draft builds).",
    )
    build.add_argument("--scaffold-data-artifacts", action="store_true", help="Scaffold figures and tables from local tabular data before building.")
    build.add_argument("--data-path", type=Path, action="append", default=[], help="Local CSV/TSV/XLSX/JSON/Parquet data file or directory.")
    build.add_argument("--auto-bind-artifacts", action="store_true", help="Bind scaffolded data artifacts into outline slides.")
    build.add_argument("--visual-review-receipt", type=Path, help="Hash-bound visual_review_receipt_v1 JSON.")
    build.set_defaults(handler=_build)

    final = commands.add_parser("finalize", help="Build, render, and QA a quick deck.")
    final.add_argument("--outline", type=Path, required=True)
    final.add_argument("--output", type=Path, required=True)
    final.add_argument("--style-preset", type=_valid_style_preset, default="auto")
    final.add_argument("--qa-dir", type=Path)
    final.add_argument("--asset-root", type=Path)
    cache_options = final.add_mutually_exclusive_group()
    cache_options.add_argument("--render-cache-dir", type=Path)
    cache_options.add_argument("--no-render-cache", action="store_true", help="Force image conversion instead of verified reuse.")
    final.add_argument("--skip-render", action="store_true", help="Skip LibreOffice/Poppler rendering and run static QA only.")
    final.set_defaults(handler=_finalize)

    audition = commands.add_parser("audition", help="Optionally compare styles on a content-matched slide subset.")
    audition.add_argument("--outline", type=Path, required=True)
    audition.add_argument("--outdir", type=Path, required=True)
    audition.add_argument(
        "--presets",
        nargs="+",
        required=True,
        help="Up to three style preset names. Run 'present.py catalog presets' to list valid names.",
    )
    audition.set_defaults(handler=_audition)

    intake = commands.add_parser("intake", help="Offer optional consequential questions and caller-signaled usage choices.")
    intake.add_argument("--prompt", required=True)
    intake.add_argument("--output", type=Path)
    intake.add_argument("--pretty", action="store_true", help="Pretty-print JSON output for terminal reading.")
    _add_intake_options(intake)
    intake.set_defaults(handler=_intake)

    qa = commands.add_parser("qa", help="Run layered geometry, design, accessibility, and optional rendered QA on a PPTX.")
    qa.add_argument("--pptx", "--input", dest="pptx", type=Path, required=True)
    qa.add_argument("--outline", type=Path)
    qa.add_argument("--out-dir", "--outdir", dest="out_dir", type=Path)
    qa.add_argument("--style-preset", type=_valid_style_preset, default="executive-clinical")
    qa.add_argument("--skip-render", action="store_true", help="Skip LibreOffice/Poppler rendering.")
    qa.add_argument("--accessibility", action="store_true", help="Run accessibility checks.")
    qa.add_argument("--strict-accessibility", action="store_true", help="Fail on accessibility warnings.")
    qa.add_argument("--run-visual-review", action="store_true", help="Create contact sheet and visual-review findings.")
    qa.add_argument("--report", type=Path)
    qa.set_defaults(handler=_qa)

    inspect = commands.add_parser("inspect", help="Inspect a standalone PPTX into stable slide and shape IDs.")
    inspect.add_argument("--input", type=Path, required=True)
    inspect.add_argument("--output", type=Path, help="Optional output manifest JSON path (prints to stdout when omitted).")
    inspect.set_defaults(handler=_inspect)

    patch = commands.add_parser("patch", help="Apply a preserve-by-default reference_deck_patch_v1 plan to a standalone PPTX.")
    patch.add_argument("--input", type=Path, required=True)
    patch.add_argument("--patch", "--plan", dest="patch", type=Path, required=True)
    patch.add_argument("--output", type=Path, required=True)
    patch.add_argument("--report", type=Path)
    patch.set_defaults(handler=_patch)

    extract_outline = commands.add_parser("extract-outline", help="Extract an editable outline.json, JSON dump, or Markdown summary from a PPTX.")
    extract_outline.add_argument("--input", type=Path, required=True)
    extract_outline.add_argument("--format", choices=("outline", "json", "markdown"), default="outline")
    extract_outline.add_argument("--output", type=Path)
    extract_outline.add_argument("--style-preset", type=_valid_style_preset, default="auto")
    extract_outline.set_defaults(handler=_extract_outline)

    extract_style = commands.add_parser("extract-style", help="Extract measurable style signals from an existing PPTX or directory.")
    extract_style.add_argument("--input", type=Path, action="append", required=True)
    extract_style.add_argument("--output", "--report", dest="output", type=Path, help="Write full style extraction JSON report.")
    extract_style.add_argument("--markdown-report", type=Path)
    extract_style.add_argument("--design-brief-fragment", type=Path)
    extract_style.add_argument("--recursive", action="store_true")
    extract_style.add_argument("--label", default="pptx-style-import")
    extract_style.set_defaults(handler=_extract_style)

    scaffold_data = commands.add_parser("scaffold-data", help="Scaffold reproducible figures, charts, and summary tables from local tabular data.")
    scaffold_data.add_argument("--workspace", type=Path, required=True)
    scaffold_data.add_argument("--data-path", type=Path, action="append", default=[])
    scaffold_data.add_argument("--run", action="store_true", help="Execute the generated figure script immediately.")
    scaffold_data.add_argument("--bind-outline", action="store_true", help="Bind matching artifact references in outline.json.")
    scaffold_data.add_argument("--overwrite", action="store_true", help="Overwrite an existing figure script.")
    scaffold_data.add_argument("--report", type=Path)
    scaffold_data.set_defaults(handler=_scaffold_data)

    return parser


def main() -> int:
    parser = _parser()
    args = parser.parse_args()
    try:
        return int(args.handler(args))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
