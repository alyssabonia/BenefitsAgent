"""Everything the screens show and every action they take.

Screens never decide anything: eligibility comes from engine/, words from
benefits/copy_en.py, program pages from benefits/content.py.
"""
from __future__ import annotations

import asyncio
import datetime as dt

import reflex as rx

from benefits import letters, present as P, store
from benefits.content import PROGRAMS, TRACK_STATUSES
from benefits.present import Card, Detail, Line, Tracked

STEPS = 6          # the six quick questions; step 7 is optional extras
ONE_YEAR = 60 * 60 * 24 * 365


class AppState(rx.State):
    # who: a random ID in a cookie. No names, no logins.
    user_id: str = rx.Cookie("", name="ba_uid", max_age=ONE_YEAR, same_site="lax")
    # per-device preferences
    larger_text: str = rx.LocalStorage("0", name="ba_large")
    high_contrast: str = rx.LocalStorage("0", name="ba_contrast")

    # ---------- screener answers ----------
    step: int = 1
    household_size: int = 1
    kids_ages: list[int] = []
    pregnant: bool = False
    pay_type: str = ""
    income_mode: str = "amount"      # "amount" | "range" | "skip"
    income: str = ""
    income_low: str = ""
    income_high: str = ""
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
    checked_docs: list[str] = []

    # ---------- tracker ----------
    apps: list[dict] = []
    editing: str = ""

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

    def _apply(self, d: dict):
        self.household_size = int(d.get("household_size") or 1)
        self.kids_ages = [int(k) for k in d.get("kids_ages", [])]
        self.pregnant = bool(d.get("pregnant"))
        self.pay_type = d.get("pay_type") or ""
        self.income_mode = d.get("income_mode") or "amount"
        self.income = "" if d.get("income") is None else str(d["income"])
        self.income_low = "" if d.get("income_low") is None else str(d["income_low"])
        self.income_high = "" if d.get("income_high") is None else str(d["income_high"])
        self.activities = list(d.get("activities", []))
        self.current_benefits = list(d.get("current_benefits", []))
        self.job_benefits = list(d.get("job_benefits", []))
        self.rent = "" if d.get("rent") is None else str(d["rent"])
        self.child_care_cost = "" if d.get("child_care_cost") is None else str(d["child_care_cost"])
        self.married = d.get("married") or ""
        imm = d.get("immigration")
        self.immigration = "yes" if imm is True else "no" if imm is False else (d.get("immigration_choice") or "")
        self.has_answers = bool(d.get("done"))

    def _answers(self) -> dict:
        return dict(
            P.blank_answers(),
            household_size=max(self.household_size, 1 + len(self.kids_ages)),
            kids_ages=list(self.kids_ages), pregnant=self.pregnant, pay_type=self.pay_type,
            income_mode=self.income_mode, income=self.income or None, income_low=self.income_low or None,
            income_high=self.income_high or None, activities=list(self.activities),
            current_benefits=list(self.current_benefits), job_benefits=list(self.job_benefits),
            rent=self.rent or None, child_care_cost=self.child_care_cost or None, married=self.married,
            immigration={"yes": True, "no": False}.get(self.immigration), immigration_choice=self.immigration,
            done=self.has_answers,
        )

    def _save(self):
        self._ensure_user()
        store.save_answers(self.user_id, self._answers())

    # ===================== screener =====================

    @rx.event
    def start(self):
        self.step = 1
        return rx.redirect("/questions")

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
        ages = list(self.kids_ages)
        ages[i] = 0 if value == "under1" else int(value)
        self.kids_ages = ages

    @rx.event
    def toggle_pregnant(self):
        self.pregnant = not self.pregnant

    @rx.event
    def choose_pay(self, value: str):
        self.pay_type = value
        if value == "not_sure" and not self.income:
            self.income_mode = "range"

    @rx.event
    def set_income_mode(self, mode: str):
        self.income_mode = mode

    @rx.event
    def set_income(self, v: str):
        self.income = _digits(v)

    @rx.event
    def set_income_low(self, v: str):
        self.income_low = _digits(v)

    @rx.event
    def set_income_high(self, v: str):
        self.income_high = _digits(v)

    @rx.event
    def set_rent(self, v: str):
        self.rent = _digits(v)

    @rx.event
    def set_child_care_cost(self, v: str):
        self.child_care_cost = _digits(v)

    @rx.event
    def toggle_activity(self, v: str):
        self.activities = _toggle(self.activities, v, exclusive="none")

    @rx.event
    def toggle_current(self, v: str):
        self.current_benefits = _toggle(self.current_benefits, v)

    @rx.event
    def toggle_job(self, v: str):
        self.job_benefits = _toggle(self.job_benefits, v, exclusive="none")

    @rx.event
    def set_married(self, v: str):
        self.married = v

    @rx.event
    def set_immigration(self, v: str):
        self.immigration = v

    @rx.var
    def step_ok(self) -> bool:
        if self.step == 2:
            return self.pay_type != ""
        if self.step == 3:
            return (self.income_mode == "skip" or (self.income_mode == "amount" and self.income != "")
                    or (self.income_mode == "range" and (self.income_low != "" or self.income_high != "")))
        if self.step == 4:
            return len(self.activities) > 0
        return True

    @rx.var
    def progress(self) -> str:
        return f"{min(self.step, STEPS) * 100 // STEPS}%"

    @rx.var
    def step_label(self) -> str:
        return "Optional" if self.step > STEPS else f"Step {self.step} of {STEPS}"

    @rx.event
    def next_step(self):
        if not self.step_ok:
            return
        self._save()
        if self.step >= STEPS + 1:
            return self._finish()
        self.step += 1
        return rx.scroll_to("top")

    @rx.event
    def back_step(self):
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
        self.step = 1
        return rx.redirect("/questions")

    @rx.event
    def save_and_exit(self):
        self._save()
        return [rx.toast("Saved on this device. Come back anytime.", duration=2500, position="top-center"),
                rx.redirect("/")]

    # ===================== programs =====================

    def _results(self) -> P.Results:
        return P.results(P.screen(self._answers()))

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
            self.checked_docs = []

    @rx.var
    def detail(self) -> Detail:
        if self.program_id not in PROGRAMS:
            return Detail()
        return P.detail(P.screen(self._answers()), self.program_id)

    @rx.var
    def prefill(self) -> list[Line]:
        if self.program_id not in PROGRAMS:
            return []
        return P.prefill(self._answers(), self.program_id)

    @rx.event
    def toggle_doc(self, doc: str):
        self.checked_docs = _toggle(self.checked_docs, doc)

    @rx.var
    def docs_ready(self) -> str:
        n = len(PROGRAMS[self.program_id].documents) if self.program_id in PROGRAMS else 0
        return f"{len(self.checked_docs)} of {n} ready"

    @rx.event
    def opened_site(self):
        self._opened_site()

    def _opened_site(self):
        self._ensure_user()
        current = {a["program_id"]: a["status"] for a in store.load_applications(self.user_id)}
        if current.get(self.program_id) in (None, "not_started"):
            store.update_application(self.user_id, self.program_id, status="started")
        self.apps = store.load_applications(self.user_id)

    @rx.event
    def mark_submitted(self):
        self._ensure_user()
        status = "on_waitlist" if self.program_id == "childcare" else "submitted"
        store.update_application(self.user_id, self.program_id, status=status)
        self.apps = store.load_applications(self.user_id)
        return [rx.toast("Added to My applications.", duration=2500, position="top-center"),
                rx.redirect("/applications")]

    @rx.event
    def finish_later(self):
        self._opened_site()
        return rx.redirect("/applications")

    # ===================== tracker =====================

    @rx.var
    def tracked(self) -> list[Tracked]:
        return P.tracked(self.apps)

    @rx.var
    def coming_up(self) -> list[Tracked]:
        rows = [t for t in P.tracked(self.apps) if t.next_date]
        return sorted(rows, key=lambda t: t.next_date)

    @rx.event
    def edit_app(self, pid: str):
        self.editing = "" if self.editing == pid else pid

    @rx.event
    def set_app_status(self, pid: str, status: str):
        store.update_application(self.user_id, pid, status=status)
        self.apps = store.load_applications(self.user_id)

    @rx.event
    def set_app_date(self, pid: str, value: str):
        store.update_application(self.user_id, pid, next_date=value)
        self.apps = store.load_applications(self.user_id)

    @rx.event
    def set_app_note(self, pid: str, value: str):
        store.update_application(self.user_id, pid, note=value[:200])
        self.apps = store.load_applications(self.user_id)

    @rx.event
    def remove_app(self, pid: str):
        store.remove_application(self.user_id, pid)
        self.apps = store.load_applications(self.user_id)
        self.editing = ""

    @rx.event
    def track_existing(self, pid: str):
        self._ensure_user()
        store.update_application(self.user_id, pid, status="approved")
        self.apps = store.load_applications(self.user_id)
        return rx.redirect("/applications")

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
        if not store.use_ai(uid):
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

    @rx.event
    def apply_letter_status(self):
        pid, status = self.letter.get("program"), self.letter.get("status")
        if pid and status:
            store.update_application(self.user_id, pid, status=status)
            self.apps = store.load_applications(self.user_id)
            return rx.redirect("/applications")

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

    @rx.var
    def root_class(self) -> str:
        return ("app" + (" large" if self.larger_text == "1" else "")
                + (" contrast" if self.high_contrast == "1" else ""))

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


TRACK_OPTIONS = TRACK_STATUSES
