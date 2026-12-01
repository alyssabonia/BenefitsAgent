"""Check that the preview's JavaScript gives exactly the same results as the Python app
for thousands of households: every status, amount, sentence, note and prefilled answer.

    python tools/build_preview.py && python tools/check_preview.py
"""
import datetime as dt
import itertools
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benefits import present as P  # noqa: E402
from benefits.content import ORDER  # noqa: E402

TODAYS = ["2026-12-01", "2028-01-01"]


def households():
    for (size, kids), income, pregnant, acts, current, married, imm, rent, cc in itertools.product(
            [(1, []), (2, [0]), (3, [7, 3]), (2, [15]), (2, [19]), (4, [1, 4, 9]), (9, [1] * 8), (6, [2, 5, 11, 14])],
            [None, ("amount", 0), ("amount", 1499), ("amount", 2140), ("amount", 3333), ("amount", 4550),
             ("amount", 5500), ("amount", 8000), ("amount", 20000), ("range", (500, 6000)), ("range", ("", 2500))],
            [False, True], [["working"], ["none"], ["school", "training"]],
            [[], ["snap"], ["masshealth", "childcare", "heating", "wic"]],
            ["", "yes"], [None, True], [None, "1,250"], [None, "300"]):
        job = ["dependent_care_fsa"] if imm else []
        d = dict(P.blank_answers(), household_size=size, kids_ages=kids, pregnant=pregnant, activities=acts,
                 current_benefits=current, married=married, immigration=imm, rent=rent, child_care_cost=cc,
                 job_benefits=job, pay_type="cash_tips")
        if income is None:
            d["income_mode"] = "skip"
        elif income[0] == "range":
            d.update(income_mode="range", income_low=income[1][0], income_high=income[1][1])
        else:
            d.update(income_mode="amount", income=income[1])
        yield d


def python_view(d, today):
    s = P.screen(d, today=dt.date.fromisoformat(today))
    r = P.results(s)
    cards = lambda cs: [[c.id, c.status_text, c.you_get, c.you_get_sub, c.start_here] for c in cs]  # noqa: E731
    out = {"headline": r.headline, "summary": r.summary, "monthly": cards(r.monthly), "tax": cards(r.tax),
           "need_info": cards(r.need_info), "not_now": cards(r.not_now), "already": cards(r.already),
           "hints": [[h.text, h.pill] for h in r.job_hints], "detail": {}, "prefill": {}}
    for pid in ORDER:
        dd = P.detail(s, pid)
        out["detail"][pid] = [dd.status_text, dd.you_get, dd.why_title, [[x.text, x.pill, x.kind] for x in dd.reasons],
                              dd.notes, dd.can_apply, dd.out_of_date]
        out["prefill"][pid] = [[x.text, x.pill] for x in P.prefill(d, pid)]
    return out


JS = r"""
const BA = require(process.argv[2]);
const cases = JSON.parse(require('fs').readFileSync(process.argv[3], 'utf8'));
const cards = (cs) => cs.map((c) => [c.id, c.status_text, c.you_get, c.you_get_sub, c.start_here]);
const out = cases.map(([d, today]) => {
  const s = BA.screen(d, today), r = BA.results(s);
  const v = {headline: r.headline, summary: r.summary, monthly: cards(r.monthly), tax: cards(r.tax),
             need_info: cards(r.need_info), not_now: cards(r.not_now), already: cards(r.already),
             hints: r.job_hints, detail: {}, prefill: {}};
  for (const pid of BA.ORDER) {
    const dd = BA.detail(s, pid);
    v.detail[pid] = [dd.status_text, dd.you_get, dd.why_title, dd.reasons.map((x) => [x.text, x.pill, x.kind]), dd.notes, dd.can_apply, dd.out_of_date];
    v.prefill[pid] = BA.prefill(d, pid);
  }
  return v;
});
process.stdout.write(JSON.stringify(out));
"""


def main():
    cases = [(d, t) for d in households() for t in TODAYS]
    expected = [python_view(d, t) for d, t in cases]
    with tempfile.TemporaryDirectory() as tmp:
        cpath, jpath = Path(tmp) / "cases.json", Path(tmp) / "run.js"
        cpath.write_text(json.dumps(cases))
        jpath.write_text(JS)
        got = json.loads(subprocess.run(["node", str(jpath), str(ROOT / "preview" / "logic.js"), str(cpath)],
                                        check=True, capture_output=True, text=True).stdout)
    bad = [(c, e, g) for c, e, g in zip(cases, expected, got) if e != g]
    print(f"{len(cases)} households checked, {len(bad)} differ")
    if bad:
        c, e, g = bad[0]
        print("first difference:", json.dumps(c))
        for k in e:
            if e[k] != g.get(k):
                print(" ", k, "\n   python:", e[k], "\n   js:    ", g.get(k))
        sys.exit(1)


if __name__ == "__main__":
    main()
