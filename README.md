# Benefits Agent

A guided helper that shows low-income working moms in Massachusetts which benefits they likely qualify for, and walks them through applying on the real state sites. **She submits; the app never does.** This is a working version of our CS 79 project by Alyssa Bonia, Audrey Cheng, Awassada Ariya and Helena Fernandes.

## Status

- [x] Eligibility engine + tests (`engine/`, `tests/engine/`)
- [x] Reflex app: screener, programs, program detail, application helper, My applications, Help, Settings
- [x] Letter explainer (Gemini; photo never saved)
- [x] Installable (PWA), Dockerfile for Railway, browser tests (`tests/e2e`)
- [ ] Português / Español (written per language)
- [ ] Text message reminders

## Run it

```bash
pip install -r requirements.txt
echo "GEMINI_API_KEY=your-key" > .env     # optional: only the letter explainer needs it
reflex run                                # http://localhost:3000
```

Screens (from the team's Figma): Start with the agent filling a sample form, six quick questions plus
optional extras, Programs, Program detail, a three-step apply helper (Documents, Your answers, Submit),
Submitted, My applications with a page per application, Explain my letter, Help, Settings.

In-chat preview: `preview/index.html` is a one-file version of the same screens that runs without a
server. `python tools/build_preview.py` rebuilds it from the real rules, program text and stylesheet,
and `python tools/check_preview.py` checks its JavaScript against the Python app on 50,688 households.

Layout:
- `engine/`: eligibility rules and math. No UI and no AI.
- `benefits/`: plain-language copy (`copy_en.py`), program pages (`content.py`), what screens show
  (`present.py`), storage (`store.py`) and the letter explainer (`letters.py`).
- `benefits_app/`: the Reflex screens. They only display what `benefits/` builds.
- `assets/styles.css` and `assets/demo.js`: one stylesheet and the start-screen animation, shared with the preview.

Deploying: see `docs/DEPLOY.md`.

## Eligibility engine

The code decides eligibility from `engine/rules/ma_2026.yaml`. AI never makes that call. Each program in the config lists:

- **Source links:** shown to the user.
- **Valid dates:** results are flagged "may be out of date" after `valid_until`.
- **Verification level:** one of `checked`, `user_provided` or `needs_verify`. `needs_verify` lists anything still to confirm.

```python
from engine import Answers, MoneyRange, Activity, evaluate

s = evaluate(Answers(household_size=3, kids_ages=[7, 3],
                     monthly_income=MoneyRange.exact(2140),
                     activities={Activity.WORKING}))
s.get("snap").estimate   # MoneyRange(low=359, high=590) per month
```

Results are codes rather than sentences, so each language's copy can be written on its own. Estimates are always ranges, and "not sure" income returns `needs_info`. The optional immigration question only adds cautions. It never changes a status.

Programs covered:
- Child care help (EEC)
- SNAP
- WIC
- MassHealth (checked person by person)
- Heating help (HEAP)
- Federal EITC
- MA EITC
- MA Child and Family Tax Credit

## Run tests

```bash
pip install -r requirements.txt
pytest                                     # engine + app logic
BENEFITS_E2E=1 pytest tests/e2e            # real browser; needs playwright
```
