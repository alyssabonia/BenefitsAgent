# Benefits Agent

A guided helper that shows low-income working moms in Massachusetts which benefits they likely qualify for, and walks them through applying on the real state sites. **She submits; the app never does.** This is a working version of our CS 79 project by Alyssa Bonia, Audrey Cheng, Awassada Ariya and Helena Fernandes.

## Status

- [x] Eligibility engine + tests (`engine/`, `tests/engine/`)
- [ ] Reflex app (screener, programs, program detail, application helper, tracker)
- [ ] Denial-letter explainer (Gemini)
- [ ] PWA, Dockerfile for Railway, Playwright tests
- [ ] Português / Español (written per language)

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
pytest
```
