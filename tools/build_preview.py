"""Build the in-chat preview (preview/index.html) from the real rules and program text.

    python tools/build_preview.py      # writes preview/data.json and preview/index.html
    python tools/check_preview.py      # proves the preview's JavaScript matches the Python engine

The preview is a single page with no server: answers and the tracker live in the
viewer's own browser. The letter explainer needs the server, so it's shown but off.
"""
import datetime as dt
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benefits import copy_en as C  # noqa: E402
from benefits.content import FAQ, ORDER, PAY_NEED, PROGRAMS, QUESTION_NOTES, TRACK_STATUSES  # noqa: E402
from benefits.present import ACTIVITIES, ANSWER_GROUPS, CURRENT, JOB, OPTION_SUB, PAY_TYPES, TRACK_KIND  # noqa: E402
from engine.rules import load_rules  # noqa: E402

DYNAMIC_NOTES = {"rules_may_be_out_of_date", "paid_when_you_file_taxes", "eitc_investment_income_limit"}


def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_plain(v) for v in o]
    if isinstance(o, dt.date):
        return o.isoformat()
    return o


def data() -> dict:
    return {
        "rules": _plain(load_rules()),
        "programs": {k: asdict(v) for k, v in PROGRAMS.items()},
        "order": ORDER,
        "track": TRACK_STATUSES,
        "notes": {k: f({}) for k, f in C.NOTES.items() if k not in DYNAMIC_NOTES},
        "job_hints": {k: list(v) for k, v in C.JOB_HINTS.items()},
        "pill": {"true": C.REASON_PILL[True], "false": C.REASON_PILL[False], "null": C.REASON_PILL[None]},
        "info_only": sorted(C.INFO_ONLY),
        "why_title": C.WHY_TITLE,
        "labels": {"pay": dict(PAY_TYPES), "act": dict(ACTIVITIES), "cur": dict(CURRENT), "job": dict(JOB)},
        "lists": {"pay": PAY_TYPES, "act": ACTIVITIES, "cur": CURRENT, "job": JOB},
        "option_sub": OPTION_SUB,
        "groups": ANSWER_GROUPS,
        "pay_need": PAY_NEED,
        "question_notes": {str(k): v for k, v in QUESTION_NOTES.items()},
        "faq": FAQ,
        "track_kind": TRACK_KIND,
    }


def main():
    out = ROOT / "preview"
    d = data()
    (out / "data.json").write_text(json.dumps(d, indent=1))
    page = (out / "page.html").read_text()
    logic = (out / "logic.js").read_text()
    blob = json.dumps(d, separators=(",", ":")).replace("</", "<\\/")
    css = (ROOT / "assets" / "styles.css").read_text()
    page = page.replace("/*__CSS__*/", css)
    page = page.replace("/*__DEMO__*/", (ROOT / "assets" / "demo.js").read_text())
    page = page.replace("/*__DATA__*/", "var PREVIEW_DATA = " + blob + ";").replace("/*__LOGIC__*/", logic)
    (out / "index.html").write_text(page)
    print("wrote", out / "index.html", f"({len(page) // 1024} KB)")


if __name__ == "__main__":
    main()
