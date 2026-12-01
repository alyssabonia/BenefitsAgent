# Putting Benefits Agent online

Same setup as HUDS Plate: one Docker container on Railway, with a small disk for the database.

## What the app needs online

- **One key:** `GEMINI_API_KEY`, for the letter explainer. Without it, everything else works.
  The letter page says the helper isn't set up yet.
- **No accounts.** Each browser gets a random ID in a cookie. "Delete my data" in Settings
  removes everything for that ID.
- **A daily AI allowance per person** (`benefits/store.py`, `AI_DAILY_LIMIT`, 10 letters a day),
  so one visitor can't use up the shared free Gemini key.

## Railway

1. railway.com → sign in with GitHub → **New Project → Deploy from GitHub repo** → `BenefitsAgent`.
2. **Attach a volume** mounted at `/data` (the Dockerfile keeps the database there).
3. **Variables:** add `GEMINI_API_KEY`.
4. **Settings → Networking → Generate Domain.** That's the link to share.
5. On a phone: Safari → Share → **Add to Home Screen**; Chrome on Android → **Install app**.

Every push to `main` redeploys.

## Before you share the link

- Go through it on your own phone as Awa: 3 people, $2,140 a month in cash and tips.
- Read the program pages and the Help questions. Change anything that doesn't sound like the team.
- Check the rules marked `needs_verify` in `engine/rules/ma_2026.yaml`.
