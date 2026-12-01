"""Everything the screens show and every action they take.

Screens never decide anything: eligibility comes from engine/, words from
benefits/copy_en.py, program pages from benefits/content.py, and what each
screen shows from benefits/present.py (the in-chat preview uses the same data).
"""
from __future__ import annotations

import asyncio
import dataclasses
import datetime as dt
import re
from zoneinfo import ZoneInfo

import reflex as rx

from benefits import letters, present as P, store
from benefits.content import PROGRAMS, TRACK_WORDS
from benefits.present import AnswerRow, Card, Detail, Line, Tracked

STEPS = 6                      # the six quick questions; step 7 is the optional extras
ONE_YEAR = 60 * 60 * 24 * 365
MA = ZoneInfo("America/New_York")
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _today() -> dt.date:
    return dt.datetime.now(MA).date()


def short_date(iso: str) -> str:
    try:
        d = dt.date.fromisoformat(iso)
    except ValueError:
        return iso
    return f"{MONTHS[d.month - 1].title()} {d.day}"


@dataclasses.dataclass
class ComingUp:
    month: str = ""
    day: str = ""
    text: str = ""
    soon: bool = False


@dataclasses.dataclass
class NeedsMore:
    id: str = ""
    name: str = ""
    note: str = ""
    due: str = ""


class AppState(rx.State):
    # who: a random ID in a cookie. No names, no logins.
    user_id: str = rx.Cookie("", name="ba_uid", max_age=ONE_YEAR, same_site="lax")
    # per-device display preferences
    larger_text: str = rx.LocalStorage("0", name="ba_large")
    high_contrast: str = rx.LocalStorage("0", name="ba_contrast")
    scheme: str = rx.LocalStorage("", name="ba_scheme")          # "" follows the phone, or "light"/"dark"

    # ---------- screener answers ----------
    step: int = 1
    return_to: str = ""              # set when editing one answer from the application helper
    household_size: int = 1
    kids_ages: list[int] = []
    pregnant: bool = False
    pay_type: str = ""
    income_mode: str = "amount"      # "amount" | "range" | "skip"
    income: str = ""
    income_low: str = ""
    income_high: str = ""
    income_ok: bool = False          # she confirmed the amount on "Your answers"
    activities: list[str] = []
    current_benefits: list[str] = []
    job_benefits: list[str] = []
    rent: str = ""
    child_care_cost: str = ""
    married: str = ""
    immigration: str = ""            # "yes" | "no" | "skip" | ""
    has_answers: bool = False

    # ---------- program pages ----------
    program_id: str = ""

    # ---------- tracker ----------
    apps: list[dict] = []
    confirm_remove: bool = False

    # ---------- letter helper ----------
    letter_text: str = ""
    letter_loading: bool = False
    letter_error: str = ""
    letter: dict = {}
    _letter_photo: bytes = b""

    # ---------- settings ----------
    confirm_delete: bool = False
    deleted: bool = False

    # ===================== loading =====================

    def _ensure_user(self):
        if not store.valid_id(self.user_id):
            self.user_id = store.new_user_id()

    @rx.event
    def on_load(self):
        self._load()

    def _load(self):
        self._ensure_user()
        saved = store.load_answers(self.user_id)
        if saved:
            self._apply(saved)
        self.apps = store.load_applications(self.user_id)
        self.confirm_remove = False
        self.confirm_delete = False

    def _apply(self, d: dict):
        def text(key):
            return "" if d.get(key) is None else str(d[key])
        self.household_size = int(d.get("household_size") or 1)
        self.kids_ages = [int(k) for k in d.get("kids_ages", [])]
        self.pregnant = bool(d.get("pregnant"))
        self.pay_type = d.get("pay_type") or ""
        self.income_mode = d.get("income_mode") or "amount"
        self.income, self.income_low, self.income_high = text("income"), text("income_low"), text("income_high")
        self.income_ok = bool(d.get("income_ok"))
        self.activities = list(d.get("activities", []))
        self.current_benefits = list(d.get("current_benefits", []))
        self.job_benefits = list(d.get("job_benefits", []))
        self.rent, self.child_care_cost = text("rent"), text("child_care_cost")
        self.married = d.get("married") or ""
        self.immigration = d.get("immigration_choice") or ""
        self.has_answers = bool(d.get("done"))

    def _answers(self) -> dict:
        return dict(
            P.blank_answers(),
            household_size=max(self.household_size, 1 + len(self.kids_ages)),
            kids_ages=list(self.kids_ages), pregnant=self.pregnant, pay_type=self.pay_type,
            income_mode=self.income_mode, income=self.income or None, income_low=self.income_low or None,
            income_high=self.income_high or None, income_ok=self.income_ok, activities=list(self.activities),
            current_benefits=list(self.current_benefits), job_benefits=list(self.job_benefits),
            rent=self.rent or None, child_care_cost=self.child_care_cost or None, married=self.married,
            immigration={"yes": True, "no": False}.get(self.immigration), immigration_choice=self.immigration,
            done=self.has_answers,
        )

    def _save(self):
        self._ensure_user()
        store.save_answers(self.user_id, self._answers())

    def _screen(self):
        return P.screen(self._answers(), today=_today())

    # ===================== quick questions =====================

    @rx.event
    def start(self):
        self.step, self.return_to = 1, ""
        return rx.redirect("/questions")

    @rx.event
    def sample(self):
        """Fill in Awa's answers (the Figma persona) to look around."""
        self._ensure_user()
        self.household_size, self.kids_ages, self.pregnant = 3, [7, 3], False
        self.pay_type, self.income_mode, self.income, self.income_low, self.income_high = "cash_tips", "amount", "2140", "", ""
        self.activities, self.current_benefits, self.job_benefits = ["working"], [], ["dependent_care_fsa"]
        self.rent, self.child_care_cost, self.married, self.immigration = "", "", "", ""
        self.income_ok, self.has_answers = False, True
        self._save()
        return [rx.redirect("/programs"), rx.toast("Showing Awa's sample answers", duration=2000, position="top-center")]

    @rx.event
    def set_household(self, n: int):
        self.household_size = max(1 + len(self.kids_ages), min(12, int(n)))

    @rx.event
    def add_kid(self):
        if len(self.kids_ages) < 10:
            self.kids_ages = self.kids_ages + [0]
            self.household_size = max(self.household_size, 1 + len(self.kids_ages))

    @rx.event
    def remove_kid(self, i: int):
        self.kids_ages = [a for j, a in enumerate(self.kids_ages) if j != i]

    @rx.event
    def set_kid_age(self, i: int, value: str):
        if 0 <= i < len(self.kids_ages) and value.isdigit() and 0 <= int(value) <= 21:
            ages = list(self.kids_ages)
            ages[i] = int(value)
            self.kids_ages = ages

    @rx.event
    def toggle_pregnant(self):
        self.pregnant = not self.pregnant

    @rx.event
    def choose_pay(self, value: str):
        if value in dict(P.PAY_TYPES):
            self.pay_type = value
            if value == "not_sure" and not self.income:
                self.income_mode = "range"

    @rx.event
    def set_income_mode(self, mode: str):
        if mode in ("amount", "range", "skip"):
            self.income_mode, self.income_ok = mode, False

    @rx.event
    def set_income(self, v: str):
        self.income, self.income_ok = _digits(v), False

    @rx.event
    def set_income_low(self, v: str):
        self.income_low, self.income_ok = _digits(v), False

    @rx.event
    def set_income_high(self, v: str):
        self.income_high, self.income_ok = _digits(v), False

    @rx.event
    def set_rent(self, v: str):
        self.rent = _digits(v)

    @rx.event
    def set_child_care_cost(self, v: str):
        self.child_care_cost = _digits(v)

    @rx.event
    def toggle_activity(self, v: str):
        if v in dict(P.ACTIVITIES):
            self.activities = _toggle(self.activities, v, exclusive="none")

    @rx.event
    def toggle_current(self, v: str):
        if v in dict(P.CURRENT):
            self.current_benefits = _toggle(self.current_benefits, v, exclusive="none")

    @rx.event
    def toggle_job(self, v: str):
        if v in dict(P.JOB):
            self.job_benefits = _toggle(self.job_benefits, v, exclusive="none")

    @rx.event
    def set_married(self, v: str):
        if v in ("", "yes", "no"):
            self.married = v

    @rx.event
    def set_immigration(self, v: str):
        if v in ("", "yes", "no", "skip"):
            self.immigration = v

    @rx.var
    def household_shown(self) -> int:
        return max(self.household_size, 1 + len(self.kids_ages))

    @rx.var
    def step_ok(self) -> bool:
        if self.step == 2:
            return self.pay_type != ""
        if self.step == 3:
            return (self.income_mode == "skip" or (self.income_mode == "amount" and self.income != "")
                    or (self.income_mode == "range" and (self.income_low != "" or self.income_high != "")))
        if self.step == 6:
            return len(self.activities) > 0
        return True

    @rx.var
    def progress(self) -> str:
        return f"{min(self.step, STEPS) * 100 // STEPS}%"

    @rx.var
    def step_label(self) -> str:
        return "Optional" if self.step > STEPS else f"Step {self.step} of {STEPS}"

    @rx.var
    def next_label(self) -> str:
        if self.return_to:
            return "Save and go back"
        return "See my programs" if self.step > STEPS else "Continue"

    @rx.var
    def good_news(self) -> str:
        names = [n for k, n in (("masshealth", "MassHealth"), ("snap", "SNAP"), ("tafdc", "TAFDC"))
                 if k in self.current_benefits]
        if not names:
            return ""
        return (f"Because you get {' and '.join(names)}, you already meet WIC's income rules, "
                "so you might not need to prove your income again.")

    @rx.event
    def next_step(self):
        if not self.step_ok:
            return
        self._save()
        if self.return_to:
            target, self.return_to = self.return_to, ""
            return rx.redirect(target)
        if self.step > STEPS:
            return self._finish()
        self.step += 1
        return rx.scroll_to("top")

    @rx.event
    def back_step(self):
        if self.return_to:
            self._save()
            target, self.return_to = self.return_to, ""
            return rx.redirect(target)
        if self.step <= 1:
            return rx.redirect("/")
        self.step -= 1

    @rx.event
    def finish(self):
        return self._finish()

    def _finish(self):
        self.has_answers = True
        self._save()
        return rx.redirect("/programs")

    @rx.event
    def edit_answers(self):
        self.step, self.return_to = 1, ""
        return rx.redirect("/questions")

    @rx.event
    def edit_step(self, step: int):
        """Change one answer from "Your answers", then come straight back."""
        self.step = max(1, min(STEPS + 1, int(step)))
        self.return_to = f"/apply/{self.program_id}/answers" if self.program_id in PROGRAMS else ""
        return rx.redirect("/questions")

    @rx.event
    def save_and_exit(self):
        self._save()
        self.return_to = ""
        return [rx.toast("Saved on this device. Come back anytime.", duration=2500, position="top-center"),
                rx.redirect("/")]

    # ===================== programs =====================

    def _results(self) -> P.Results:
        return P.results(self._screen())

    @rx.var
    def headline(self) -> str:
        return self._results().headline

    @rx.var
    def summary(self) -> str:
        return self._results().summary

    @rx.var
    def monthly_cards(self) -> list[Card]:
        return self._results().monthly

    @rx.var
    def tax_cards(self) -> list[Card]:
        return self._results().tax

    @rx.var
    def need_info_cards(self) -> list[Card]:
        return self._results().need_info

    @rx.var
    def not_now_cards(self) -> list[Card]:
        return self._results().not_now

    @rx.var
    def already_cards(self) -> list[Card]:
        return self._results().already

    @rx.var
    def job_hints(self) -> list[Line]:
        return self._results().job_hints

    @rx.event
    def open_program(self, pid: str):
        self._load()
        if pid in PROGRAMS:
            self.program_id = pid

    @rx.var
    def detail(self) -> Detail:
        if self.program_id not in PROGRAMS:
            return Detail()
        return P.detail(self._screen(), self.program_id)

    # ===================== applying =====================

    @rx.var
    def answer_rows(self) -> list[AnswerRow]:
        if self.program_id not in PROGRAMS or not self.has_answers:
            return []
        return P.answer_rows(self._answers(), self.program_id, self.income_ok)

    @rx.var
    def income_confirm(self) -> str:
        """The income to confirm on "Your answers" ("" when there's nothing to confirm)."""
        if self.income_ok or self.income_mode == "skip" or not self.has_answers:
            return ""
        for r in self.answer_rows:
            if r.text.startswith("Monthly income") and r.value != "Not sure yet":
                return r.value + " a month"
        return ""

    @rx.event
    def confirm_income(self):
        self.income_ok = True
        self._save()

    @rx.event
    def opened_site(self):
        self._ensure_user()
        current = {a["program_id"]: a["status"] for a in store.load_applications(self.user_id)}
        if current.get(self.program_id) in (None, "not_started"):
            store.update_application(self.user_id, self.program_id, status="started")
        self.apps = store.load_applications(self.user_id)

    @rx.event
    def mark_submitted(self):
        self._ensure_user()
        if self.program_id not in PROGRAMS:
            return
        status = "on_waitlist" if self.program_id == "childcare" else "submitted"
        store.update_application(self.user_id, self.program_id, status=status)
        self.apps = store.load_applications(self.user_id)
        return rx.redirect(f"/submitted/{self.program_id}")

    @rx.event
    def finish_later(self):
        self._ensure_user()
        if self.program_id in PROGRAMS and self.program_id not in {a["program_id"] for a in self.apps}:
            store.update_application(self.user_id, self.program_id, status="started")
        self.apps = store.load_applications(self.user_id)
        return [rx.redirect("/applications"), rx.toast("Saved in My applications.", duration=2000, position="top-center")]

    @rx.var
    def current_status(self) -> str:
        for a in self.apps:
            if a["program_id"] == self.program_id:
                return a["status"]
        return ""

    @rx.var
    def current_status_text(self) -> str:
        return TRACK_WORDS.get(self.current_status, "")

    @rx.var
    def current_status_kind(self) -> str:
        return P.TRACK_KIND.get(self.current_status, "muted")

    @rx.var
    def next_card(self) -> Card:
        c = P.next_up(self._screen(), {a["program_id"] for a in self.apps} | {self.program_id})
        return c or Card()

    @rx.var
    def next_time(self) -> str:
        return self.next_card.your_time.replace("~", "")

    @rx.var
    def next_button(self) -> str:
        c = self.next_card
        if not c.id:
            return ""
        return f"Start {c.name}" + ("" if PROGRAMS[c.id].group == "tax" else " application")

    # ===================== my applications =====================

    @rx.var
    def greeting(self) -> str:
        h = dt.datetime.now(MA).hour
        return "Good morning." if h < 12 else "Good afternoon." if h < 17 else "Good evening."

    @rx.var
    def tracked(self) -> list[Tracked]:
        rows = P.tracked(self.apps)
        cards = {c.id: c for c in self._results().monthly + self._results().tax}
        for t in rows:
            c = cards.get(t.id)
            t.note = t.note or (("About " + c.you_get) if c and "$" in c.you_get else PROGRAMS[t.id].you_get)
        return rows

    @rx.var
    def needs_more(self) -> list[NeedsMore]:
        return [NeedsMore(id=t.id, name=t.name, note=t.note or "Check your letter",
                          due=("Due " + short_date(t.next_date)) if t.next_date else "")
                for t in P.tracked(self.apps) if t.status == "need_more_info"]

    @rx.var
    def coming_up(self) -> list[ComingUp]:
        out = []
        today = _today()
        for t in sorted((t for t in P.tracked(self.apps) if t.next_date), key=lambda t: t.next_date):
            try:
                d = dt.date.fromisoformat(t.next_date)
            except ValueError:
                continue
            days = (d - today).days
            out.append(ComingUp(month=MONTHS[d.month - 1], day=str(d.day),
                                text=f"{t.name}: {t.note or t.status_text}" + (" (past)" if days < 0 else ""),
                                soon=0 <= days <= 14))
        return out

    @rx.event
    def open_app(self, pid: str):
        self._load()
        if pid in PROGRAMS:
            self.program_id = pid
        if pid not in {a["program_id"] for a in self.apps}:
            return rx.redirect("/applications")

    @rx.var
    def app_row(self) -> dict:
        for a in self.apps:
            if a["program_id"] == self.program_id:
                return {"status": a["status"], "next_date": a.get("next_date") or "", "note": a.get("note") or "",
                        "added": short_date((a.get("updated") or "")[:10])}
        return {"status": "", "next_date": "", "note": "", "added": ""}

    @rx.var
    def app_estimate(self) -> str:
        c = next((c for c in self._results().monthly + self._results().tax if c.id == self.program_id), None)
        if c and "$" in c.you_get:
            return c.you_get
        return PROGRAMS[self.program_id].you_get if self.program_id in PROGRAMS else ""

    def _known(self, pid: str) -> bool:
        return pid in PROGRAMS and pid in {a["program_id"] for a in self.apps}

    @rx.event
    def set_app_status(self, pid: str, status: str):
        if self._known(pid) and status in TRACK_WORDS:
            store.update_application(self.user_id, pid, status=status)
            self.apps = store.load_applications(self.user_id)

    @rx.event
    def set_app_date(self, pid: str, value: str):
        if self._known(pid) and (value == "" or DATE_RE.match(value)):
            store.update_application(self.user_id, pid, next_date=value)
            self.apps = store.load_applications(self.user_id)

    @rx.event
    def set_app_note(self, pid: str, value: str):
        if self._known(pid):
            store.update_application(self.user_id, pid, note=value.strip()[:200])
            self.apps = store.load_applications(self.user_id)

    @rx.event
    def ask_remove(self):
        self.confirm_remove = not self.confirm_remove

    @rx.event
    def remove_app(self):
        if self._known(self.program_id):
            store.remove_application(self.user_id, self.program_id)
        self.apps = store.load_applications(self.user_id)
        self.confirm_remove = False
        return [rx.redirect("/applications"), rx.toast("Removed from your list.", duration=2000, position="top-center")]

    @rx.event
    def track_existing(self):
        self._ensure_user()
        if self.program_id in PROGRAMS:
            store.update_application(self.user_id, self.program_id, status="approved")
            self.apps = store.load_applications(self.user_id)
            return rx.redirect(f"/applications/{self.program_id}")

    # ===================== letter helper =====================

    @rx.event
    def set_letter_text(self, v: str):
        self.letter_text = v[: letters.MAX_TEXT]

    @rx.event
    async def upload_letter(self, files: list[rx.UploadFile]):
        """The photo is held in memory only until Gemini has read it."""
        self.letter_error, self.letter = "", {}
        if not files:
            return
        self._letter_photo = await files[0].read()
        self.letter_loading = True
        return AppState.read_letter

    @rx.event
    def explain_text(self):
        self.letter_error, self.letter = "", {}
        if not self.letter_text.strip():
            self.letter_error = "Paste the words from your letter first."
            return
        self._letter_photo = b""
        self.letter_loading = True
        return AppState.read_letter

    @rx.event(background=True)
    async def read_letter(self):
        async with self:
            self._ensure_user()
            photo, text, uid = self._letter_photo, self.letter_text, self.user_id
            self._letter_photo = b""
        result: dict = {}
        error = ""
        if not letters.has_key():
            error = "The letter helper isn't set up yet. For help now, call 2-1-1."
        elif not store.use_ai(uid):
            error = "You've used today's letter explanations. Try again tomorrow, or call 2-1-1 for help now."
        else:
            try:
                result = await asyncio.to_thread(letters.explain, photo or None, None if photo else text)
            except letters.LetterError as exc:
                error = str(exc) + "."
        async with self:
            self.letter, self.letter_error, self.letter_loading = result, error, False

    @rx.var
    def letter_steps(self) -> list[str]:
        return list(self.letter.get("next_steps", [])) if self.letter else []

    @rx.var
    def letter_can_update(self) -> bool:
        return bool(self.letter.get("program")) and bool(self.letter.get("status"))

    @rx.event
    def apply_letter_status(self):
        pid, status = self.letter.get("program"), self.letter.get("status")
        if pid in PROGRAMS and status in TRACK_WORDS:
            self._ensure_user()
            store.update_application(self.user_id, pid, status=status)
            self.apps = store.load_applications(self.user_id)
            return rx.redirect(f"/applications/{pid}")

    @rx.event
    def clear_letter(self):
        self.letter, self.letter_error, self.letter_text = {}, "", ""

    # ===================== settings =====================

    @rx.event
    def toggle_large(self):
        self.larger_text = "0" if self.larger_text == "1" else "1"

    @rx.event
    def toggle_contrast(self):
        self.high_contrast = "0" if self.high_contrast == "1" else "1"

    @rx.event
    def set_scheme(self, v: str):
        if v in ("", "light", "dark"):
            self.scheme = v

    @rx.var
    def root_class(self) -> str:
        return ("app" + (" large" if self.larger_text == "1" else "") + (" contrast" if self.high_contrast == "1" else "")
                + (f" scheme-{self.scheme}" if self.scheme in ("light", "dark") else ""))

    @rx.event
    def ask_delete(self):
        self.confirm_delete = not self.confirm_delete

    @rx.event
    def delete_everything(self):
        if store.valid_id(self.user_id):
            store.delete_user(self.user_id)
        self.reset()
        self.user_id = store.new_user_id()
        self.deleted = True

    @rx.var
    def resume_code(self) -> str:
        return self.user_id

    @rx.event
    def resume(self):
        code = (self.router.url.query_parameters.get("code") or "").strip().lower()
        if store.valid_id(code) and store.load_answers(code) is not None:
            self.user_id = code
            self._load()
            return rx.redirect("/applications" if self.apps else "/programs")
        return rx.redirect("/")


def _digits(v: str) -> str:
    out = "".join(c for c in str(v) if c.isdigit())[:7]
    return out.lstrip("0") or ("0" if out else "")


def _toggle(items: list[str], v: str, exclusive: str | None = None) -> list[str]:
    if v in items:
        return [x for x in items if x != v]
    if exclusive and v == exclusive:
        return [v]
    return [x for x in items if x != exclusive] + [v]
