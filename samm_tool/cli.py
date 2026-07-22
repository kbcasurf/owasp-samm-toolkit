"""Command-line interface for owasp-samm-toolkit.

Commands:
  init      write a blank assessment template (and a target profile)
  score     print current maturity scores for an assessment
  roadmap   print a prioritised improvement roadmap
  report    generate a Markdown report + SVG radar
"""

import argparse
import os
import sys

import yaml

from . import assessment, model, radar, report, roadmap, scoring


def _ensure_parent(path):
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)


def _cmd_init(args):
    _ensure_parent(args.output)
    with open(args.output, "w", encoding="utf-8") as fh:
        yaml.safe_dump(assessment.template_dict(), fh, sort_keys=False)
    print(f"Wrote blank assessment template -> {args.output}")
    if args.target:
        _ensure_parent(args.target)
        targets = {"targets": roadmap.uniform_target(args.target_level)}
        with open(args.target, "w", encoding="utf-8") as fh:
            yaml.safe_dump(targets, fh, sort_keys=False)
        print(f"Wrote target profile (all practices = {args.target_level}) -> {args.target}")


def _cmd_score(args):
    _meta, answers = assessment.load(args.assessment)
    print(f"Overall maturity: {scoring.overall_score(answers):.2f} / 3.00\n")
    for f in model.BUSINESS_FUNCTIONS:
        print(f"{f:<16} {scoring.function_score(answers, f):.2f}")
    print()
    for code in model.practice_codes():
        print(f"  {code}  {model.practice_name(code):<28} {scoring.practice_score(answers, code):.2f}")


def _cmd_roadmap(args):
    _meta, answers = assessment.load(args.assessment)
    targets = _resolve_targets(args)
    items = roadmap.build(answers, targets)
    if not items:
        print("All practices meet or exceed their target.")
        return
    for n, it in enumerate(items, 1):
        print(f"{n}. {it['code']} {it['practice']} (gap +{it['gap']:.2f}, "
              f"{it['current']:.2f} -> {it['target']:.2f})")
        for a in it["actions"]:
            print(f"     stream {a['stream']} -> L{a['next_level']}: {a['objective']}")


def _cmd_report(args):
    meta, answers = assessment.load(args.assessment)
    targets = _resolve_targets(args)
    os.makedirs(args.outdir, exist_ok=True)

    fscores = scoring.function_scores(answers)
    tfunc = {f: sum(targets[c] for c in model.practices_in(f)) / len(model.practices_in(f))
             for f in model.BUSINESS_FUNCTIONS}
    svg = radar.render(fscores, targets=tfunc)
    radar_name = "radar.svg"
    with open(os.path.join(args.outdir, radar_name), "w", encoding="utf-8") as fh:
        fh.write(svg)

    md = report.render_markdown(meta, answers, targets, radar_filename=radar_name)
    report_path = os.path.join(args.outdir, "report.md")
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write(md)
    print(f"Wrote {report_path} and {os.path.join(args.outdir, radar_name)}")


def _cmd_web(args):
    from .webapp import create_app  # lazy: keep Flask optional for the YAML/CLI path

    app = create_app()
    app.run(host=args.host, port=args.port, debug=args.debug)


def _resolve_targets(args):
    if getattr(args, "target", None):
        return roadmap.load_target(args.target, default=args.target_level)
    return roadmap.uniform_target(args.target_level)


def build_parser():
    parser = argparse.ArgumentParser(prog="samm-tool",
                                     description="OWASP SAMM v2 assessment toolkit")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="write a blank assessment template")
    p_init.add_argument("-o", "--output", default="assessment.yaml")
    p_init.add_argument("--target", help="also write a target profile to this path")
    p_init.add_argument("--target-level", type=float, default=2.0)
    p_init.set_defaults(func=_cmd_init)

    p_score = sub.add_parser("score", help="print maturity scores")
    p_score.add_argument("assessment")
    p_score.set_defaults(func=_cmd_score)

    p_road = sub.add_parser("roadmap", help="print an improvement roadmap")
    p_road.add_argument("assessment")
    p_road.add_argument("--target", help="target profile YAML")
    p_road.add_argument("--target-level", type=float, default=2.0)
    p_road.set_defaults(func=_cmd_roadmap)

    p_report = sub.add_parser("report", help="generate a Markdown report + radar SVG")
    p_report.add_argument("assessment")
    p_report.add_argument("-d", "--outdir", default="reports")
    p_report.add_argument("--target", help="target profile YAML")
    p_report.add_argument("--target-level", type=float, default=2.0)
    p_report.set_defaults(func=_cmd_report)

    p_web = sub.add_parser("web", help="run the local web interview app")
    p_web.add_argument("--host", default="127.0.0.1")
    p_web.add_argument("--port", type=int, default=5000)
    p_web.add_argument("--debug", action="store_true")
    p_web.set_defaults(func=_cmd_web)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except (ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
