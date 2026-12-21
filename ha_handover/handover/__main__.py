"""Command line: python -m handover --role emergency --out folder.html --pdf"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from . import answers as qa
from .collect import CollectError, collect
from .render import ROLES, build, write_pdf


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="handover", description="Create a handover folder from Home Assistant")
    p.add_argument("--ha-url", default=os.environ.get("HA_URL"), help="the token is read from HA_TOKEN")
    p.add_argument("--raw", type=Path, help="use saved data instead of a live instance")
    p.add_argument("--save-raw", type=Path, help="save the data read. NOT filtered, keep it private")
    p.add_argument("--answers", type=Path, help="questionnaire as YAML")
    p.add_argument("--language", help="overrides the language of the questionnaire")
    p.add_argument("--role", choices=ROLES, default="emergency")
    p.add_argument("--out", type=Path, default=Path("handover.html"))
    p.add_argument("--pdf", action="store_true")
    args = p.parse_args(argv)
    try:
        if args.answers and not args.answers.exists():
            raise qa.AnswersError(f"{args.answers} does not exist")
        answers = qa.load(args.answers) if args.answers else {}
        raw = (json.loads(args.raw.read_text(encoding="utf-8")) if args.raw
               else asyncio.run(collect(args.ha_url, os.environ.get("HA_TOKEN"))))
    except (CollectError, qa.AnswersError, OSError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    if args.save_raw:
        args.save_raw.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    if args.language:
        settings = qa.normalize({"settings": answers.get("settings")})["settings"]
        answers["settings"] = {**settings, "language": args.language}
    result = build(raw, answers, args.role)
    args.out.write_text(result["html"], encoding="utf-8")
    print(args.out)
    if args.pdf:
        write_pdf(result["html"], args.out.with_suffix(".pdf"))
        print(args.out.with_suffix(".pdf"))
    if result["filtered"]:
        print(f"{result['filtered']} places in the questionnaire looked like a secret and were removed",
              file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
