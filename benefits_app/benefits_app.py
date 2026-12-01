"""Benefits Agent (Reflex).

Run from the repo root:  reflex run     then open http://localhost:3000
"""
import reflex as rx

from benefits.content import ORDER, PROGRAMS, TRACK_STATUSES
from benefits.present import apply_name, ACTIVITIES, CURRENT, JOB, PAY_TYPES, Card, Line, Tracked
from benefits_app.state import STEPS, AppState

FONTS = ("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700"
         "&family=Newsreader:opsz,wght@6..72,400;6..72,500&display=swap")

TABS = [("Programs", "/programs"), ("My applications", "/applications"), ("Help", "/help"), ("Settings", "/settings")]

PAY_NEED = {
    "one_job": "Your last 4 weeks of pay stubs. A phone photo is fine.",
    "more_jobs": "Recent pay stubs from each job. A phone photo is fine.",
    "cash_tips": "Cash or tips: a signed note from whoever pays you, or your own written estimate. A phone photo is fine.",
    "not_sure": "That's okay. A rough guess or a range works. You can change it later.",
}


# ===================== shared pieces =====================

def top(active: str = ""):
    return rx.box(
        rx.link("Benefits Agent", href="/", class_name="brand", underline="none"),
        rx.box(*[rx.link(label, href=href, class_name="on" if label == active else "", underline="none")
                 for label, href in TABS], class_name="desk-tabs"),
        rx.link("English", href="/settings", class_name="lang", aria_label="Language: English. Change in Settings",
                underline="none"),
        class_name="top",
    )


def tabs(active: str):
    return rx.el.nav(*[rx.link(label, href=href, class_name="on" if label == active else "", underline="none",
                               aria_current="page" if label == active else None)
                       for label, href in TABS], class_name="tabs", aria_label="Main")


def page(*children, active: str = "", wide: bool = False, show_tabs: bool = True, outer: str = ""):
    return rx.box(
        rx.box(top(active), *children, class_name="wrap" + (" wide" if wide else ""), id="top"),
        tabs(active) if show_tabs else rx.fragment(),
        class_name=AppState.root_class + ("" if show_tabs else " noTabs") + (" " + outer if outer else ""),
        on_mount=AppState.on_load,
    )


def pill(text, kind):
    return rx.el.span(text, class_name="pill " + kind)


def fact(label, value):
    return rx.box(rx.el.span(label), rx.el.span(value), class_name="fact")


def primary(label, **props):
    return rx.el.button(label, class_name="btn", **props)


# ===================== 01 Start =====================

def start_page():
    return rx.box(
        rx.box(
            top(),
            rx.el.h1("Help you've earned. We find it, and walk you through the forms.", class_name="hero"),
            rx.el.p("Answer 6 quick questions, about 3 minutes, to see what you may qualify for. "
                    "No account needed.", class_name="sub", style={"font_size": "1.08em"}),
            rx.box(
                rx.box(rx.el.span("Child care help", class_name="pill info"), rx.el.span("Checking…", class_name="small"),
                       class_name="callout"),
                rx.box(fact("Your child is under 13", "Yes"), fact("You're working", "Yes"),
                       fact("Your income is within the limit", "Yes"), class_name="facts", style={"margin_top": "12px"}),
                rx.el.p("Estimates come from the state's published rules. The agency makes the final decision.",
                        class_name="small", style={"margin": "8px 0 0"}),
                class_name="card", aria_hidden="true",
            ),
            rx.cond(AppState.has_answers,
                    rx.link("See my programs", href="/programs", class_name="btn ghost", underline="none",
                            style={"margin": "18px 0 10px"})),
            rx.el.button("I'm ready", on_click=AppState.start, class_name="btn", style={"margin_top": "12px"}),
            rx.el.p("Free and private · ", rx.link("How we protect your data", href="/help#privacy"),
                    class_name="small", style={"text_align": "center", "margin_top": "14px"}),
            class_name="wrap", style={"padding_bottom": "40px"},
        ),
        class_name=AppState.root_class + " pinkpage", on_mount=AppState.on_load,
        style={"background": "var(--pink)", "min_height": "100vh"},
    )


# ===================== 02-03 Quick questions =====================

def option(label, on, on_click, multi=False):
    return rx.el.button(rx.el.span(class_name="box" if multi else "dot"), rx.el.span(label),
                        class_name=rx.cond(on, "opt on", "opt"), on_click=on_click, type="button",
                        role="checkbox" if multi else "radio", aria_checked=on)


AGE_OPTIONS = [("under1", "Under 1")] + [(str(i), str(i)) for i in range(1, 22)]


def kid_row(age, i):
    return rx.box(
        rx.el.select(*[rx.el.option(label if v != "under1" else label, value=v) for v, label in AGE_OPTIONS],
                     value=rx.cond(age == 0, "under1", age.to_string()),
                     on_change=lambda v: AppState.set_kid_age(i, v), class_name="input",
                     aria_label="Child's age"),
        rx.el.span("years old", class_name="small"),
        rx.el.button("Remove", on_click=AppState.remove_kid(i), class_name="x", type="button"),
        class_name="kid",
    )


def q_household():
    return rx.fragment(
        rx.el.h1("Who lives with you?", class_name="title"),
        rx.el.p("Count yourself, your kids, and anyone you share money or food with.", class_name="sub"),
        rx.el.h3("Your children", class_name="h3"),
        rx.foreach(AppState.kids_ages, kid_row),
        rx.el.button("+ Add a child", on_click=AppState.add_kid, class_name="btn ghost small", type="button"),
        rx.el.h3("Everyone in your household, including you", class_name="h3"),
        rx.box(rx.el.button("−", on_click=AppState.set_household(AppState.household_size - 1), type="button",
                            aria_label="One fewer person"),
               rx.el.b(AppState.household_size, aria_live="polite"),
               rx.el.button("+", on_click=AppState.set_household(AppState.household_size + 1), type="button",
                            aria_label="One more person"),
               class_name="stepper"),
        rx.box(option("I'm pregnant", AppState.pregnant, AppState.toggle_pregnant, multi=True),
               style={"margin_top": "18px"}),
    )


def q_pay():
    return rx.fragment(
        rx.el.h1("How do you usually get paid?", class_name="title"),
        *[option(label, AppState.pay_type == v, AppState.choose_pay(v)) for v, label in PAY_TYPES],
        rx.cond(AppState.pay_type != "",
                rx.box(rx.el.b("What you'll need"),
                       rx.match(AppState.pay_type, *[(k, v) for k, v in PAY_NEED.items()], ""),
                       class_name="need")),
    )


def money_input(value, on_change, label, placeholder="0"):
    return rx.el.label(rx.el.span(label),
                       rx.box(rx.el.input(value=value, on_change=on_change, input_mode="numeric",
                                          placeholder=placeholder, class_name="input", aria_label=label),
                              class_name="money"),
                       class_name="field")


def q_income():
    return rx.fragment(
        rx.el.h1("About how much do you get in a month?", class_name="title"),
        rx.el.p("Before taxes. Cash and tips count. A rough guess is fine.", class_name="sub"),
        rx.box(rx.el.button("About the same", class_name=rx.cond(AppState.income_mode == "amount", "on", ""),
                            on_click=AppState.set_income_mode("amount"), type="button"),
               rx.el.button("It changes", class_name=rx.cond(AppState.income_mode == "range", "on", ""),
                            on_click=AppState.set_income_mode("range"), type="button"),
               rx.el.button("I'm not sure", class_name=rx.cond(AppState.income_mode == "skip", "on", ""),
                            on_click=AppState.set_income_mode("skip"), type="button"),
               class_name="seg", role="group", aria_label="How steady is your pay"),
        rx.match(
            AppState.income_mode,
            ("amount", money_input(AppState.income, AppState.set_income, "In a usual month")),
            ("range", rx.box(money_input(AppState.income_low, AppState.set_income_low, "In a slow month"),
                             money_input(AppState.income_high, AppState.set_income_high, "In a busy month"),
                             class_name="row")),
            rx.box(rx.el.b("That's okay"), "We'll show programs that don't depend on income, and you can add "
                   "a guess any time to see the rest.", class_name="need"),
        ),
    )


def q_activity():
    return rx.fragment(
        rx.el.h1("Are you working or in school?", class_name="title"),
        rx.el.p("Pick all that fit.", class_name="sub"),
        *[option(label, AppState.activities.contains(v), AppState.toggle_activity(v), multi=True)
          for v, label in ACTIVITIES],
    )


def q_current():
    return rx.fragment(
        rx.el.h1("Do you get any of these now?", class_name="title"),
        rx.el.p("Pick all that fit, or skip.", class_name="sub"),
        *[option(label, AppState.current_benefits.contains(v), AppState.toggle_current(v), multi=True)
          for v, label in CURRENT],
    )


def q_job():
    return rx.fragment(
        rx.el.h1("Does your job offer any of these?", class_name="title"),
        rx.el.p("Some jobs have benefits that help with child care costs.", class_name="sub"),
        *[option(label, AppState.job_benefits.contains(v), AppState.toggle_job(v), multi=True) for v, label in JOB],
    )


def q_optional():
    return rx.fragment(
        rx.el.h1("A few more, if you like", class_name="title"),
        rx.el.p("These make your estimates closer. Skip any of them.", class_name="sub"),
        money_input(AppState.rent, AppState.set_rent, "Rent or mortgage plus utilities, a month"),
        money_input(AppState.child_care_cost, AppState.set_child_care_cost, "What you pay for child care, a month"),
        rx.el.h3("Are you married and filing taxes together?", class_name="h3"),
        rx.box(*[rx.el.button(label, class_name=rx.cond(AppState.married == v, "on", ""),
                              on_click=AppState.set_married(v), type="button")
                 for v, label in (("no", "No"), ("yes", "Yes"), ("", "Not sure"))], class_name="seg"),
        rx.el.h3("Is anyone in your home not a U.S. citizen?", class_name="h3"),
        rx.el.p("This only adds tips for your family. It never changes your results, and we don't share it.",
                class_name="small", style={"margin": "0 0 4px"}),
        rx.box(*[rx.el.button(label, class_name=rx.cond(AppState.immigration == v, "on", ""),
                              on_click=AppState.set_immigration(v), type="button")
                 for v, label in (("no", "No"), ("yes", "Yes"), ("skip", "Prefer not to say"))], class_name="seg"),
    )


def questions_page():
    return page(
        rx.box(
            rx.box(rx.el.button("‹ Back", on_click=AppState.back_step, class_name="linkbtn",
                                style={"text_decoration": "none"}),
                   rx.box(AppState.step_label, " · ",
                          rx.el.button("Save & exit", on_click=AppState.save_and_exit, class_name="linkbtn")),
                   class_name="stepbar"),
            rx.box(rx.el.i(style={"width": AppState.progress}), class_name="track", role="progressbar",
                   aria_label="Progress"),
        ),
        rx.match(AppState.step, (1, q_household()), (2, q_pay()), (3, q_income()), (4, q_activity()),
                 (5, q_current()), (6, q_job()), q_optional()),
        rx.box(rx.box(
            rx.el.button(rx.cond(AppState.step > STEPS, "See my programs", "Continue"),
                         on_click=AppState.next_step, disabled=~AppState.step_ok, class_name="btn"),
            rx.cond(AppState.step == STEPS,
                    rx.el.button("Skip extras and see my programs", on_click=AppState.finish, class_name="linkbtn",
                                 style={"display": "block", "margin": "12px auto 0"})),
        ), class_name="sticky"),
        show_tabs=False,
    )


# ===================== 04 Programs =====================

def program_card(c: Card):
    return rx.box(
        rx.box(rx.cond(c.start_here, rx.el.span("Start here", class_name="starthere")),
               pill(c.status_text, c.status_kind), class_name="cardhead"),
        rx.el.div(c.name, class_name="pname"),
        rx.el.p(c.blurb, class_name="blurb"),
        rx.el.p(c.you_get, class_name="get"),
        rx.el.p(c.you_get_sub, class_name="getsub"),
        rx.box(fact("Your time", c.your_time), fact("Apply by", c.apply_by), fact("You'll still do", c.still_do),
               class_name="facts"),
        rx.link(rx.el.span("See details"), rx.el.span("›"), href=c.href, class_name="more", underline="none",
                aria_label="See details for " + c.name),
        class_name="card",
    )


def small_card(c: Card):
    return rx.link(rx.box(rx.el.b(c.name), rx.el.br(), rx.el.span(c.status_text, class_name="small")),
                   rx.el.span("›"), href=c.href, class_name="trow", underline="none")


def hint_card(h: Line):
    return rx.box(rx.el.span("From your job", class_name="starthere"),
                  rx.el.div(h.text, class_name="pname"), rx.el.p(h.pill, class_name="blurb"),
                  rx.el.p("Lowers your taxes", class_name="get"),
                  rx.box(fact("Your time", "~5 min"), fact("Sign up", "Open enrollment or a life change"),
                         fact("You'll still do", "Ask your employer"), class_name="facts"),
                  class_name="card")


def programs_page():
    return page(
        rx.cond(
            ~AppState.has_answers,
            rx.box(rx.el.h1("Let's see what you may qualify for", class_name="title"),
                   rx.el.p("Answer 6 quick questions first. It takes about 3 minutes.", class_name="sub"),
                   rx.el.button("Start", on_click=AppState.start, class_name="btn")),
            rx.fragment(
                rx.box(rx.el.h1(AppState.headline, class_name="title"),
                       rx.el.p(AppState.summary, class_name="sub"),
                       rx.el.button("Change my answers", on_click=AppState.edit_answers, class_name="linkbtn"),
                       class_name="band"),
                rx.cond(AppState.monthly_cards.length() > 0,
                        rx.box(rx.foreach(AppState.monthly_cards, program_card), class_name="grid2")),
                rx.cond(AppState.tax_cards.length() > 0, rx.fragment(
                    rx.el.h2("At tax time", class_name="h2"),
                    rx.el.p("Paid once a year when you file. Free tax helpers can file for you.", class_name="sub"),
                    rx.box(rx.foreach(AppState.tax_cards, program_card), class_name="grid2"))),
                rx.cond(AppState.job_hints.length() > 0, rx.fragment(
                    rx.el.h2("From your job", class_name="h2"), rx.foreach(AppState.job_hints, hint_card))),
                rx.cond(AppState.need_info_cards.length() > 0, rx.fragment(
                    rx.el.h2("Need a bit more to tell", class_name="h2"),
                    rx.el.p("Add a rough monthly income to check these.", class_name="sub"),
                    rx.box(rx.foreach(AppState.need_info_cards, small_card), class_name="card tight"))),
                rx.cond(AppState.already_cards.length() > 0, rx.fragment(
                    rx.el.h2("You already get", class_name="h2"),
                    rx.box(rx.foreach(AppState.already_cards, small_card), class_name="card tight"))),
                rx.cond(AppState.not_now_cards.length() > 0, rx.el.details(
                    rx.el.summary("Probably not right now (", AppState.not_now_cards.length(), ")"),
                    rx.el.p("Things change. If your pay or family changes, check again."),
                    rx.box(rx.foreach(AppState.not_now_cards, small_card), class_name="card tight"),
                    style={"margin_top": "18px"})),
                rx.el.p("These are estimates from the state's published rules, not a decision. "
                        "Each program decides when you apply.", class_name="small", style={"margin_top": "24px"}),
            ),
        ),
        active="Programs", wide=True,
    )


# ===================== 05 Program detail =====================

def reason_row(r: Line):
    return rx.box(rx.el.span(r.text), pill(r.pill, r.kind), class_name="reason")


def detail_page(pid: str):
    p = PROGRAMS[pid]
    d = AppState.detail
    return page(
        rx.link("‹ All programs", href="/programs", class_name="back", underline="none"),
        rx.el.h1(p.name, class_name="title"),
        rx.el.p(p.agency, class_name="sub"),
        rx.cond(AppState.has_answers, pill(d.status_text, d.status_kind)),
        rx.box(rx.box(rx.box(rx.el.small("You get"), rx.el.b(d.you_get)),
                      rx.box(rx.el.small("Your time"), rx.el.b(p.your_time)),
                      rx.box(rx.el.small("Wait"), rx.el.b(p.wait)), class_name="triad"),
               class_name="card"),
        rx.el.p(p.blurb),
        rx.cond(AppState.has_answers, rx.fragment(
            rx.el.h2("Why", class_name="h2"),
            rx.box(rx.foreach(d.reasons, reason_row), class_name="card tight"),
            rx.cond(d.notes.length() > 0, rx.fragment(
                rx.el.h3("Good to know", class_name="h3"),
                rx.el.ul(rx.foreach(d.notes, lambda n: rx.el.li(n)), class_name="notes"))),
            rx.cond(d.out_of_date, rx.box("These rules may be out of date. Check the source links below.",
                                          class_name="warnbox")),
        )),
        rx.el.h2("What you'll need", class_name="h2"),
        rx.box(rx.el.ul(*[rx.el.li(doc) for doc in p.documents], class_name="notes"), class_name="card"),
        rx.el.h2("What happens next", class_name="h2"),
        rx.box(rx.el.ol(
            rx.el.li(rx.box(rx.el.b("Get your documents ready"), rx.el.br(), rx.el.span("A phone photo is fine",
                                                                                        class_name="small"))),
            rx.el.li(rx.box(rx.el.b("Copy your answers into " + p.site_name), rx.el.br(),
                            rx.el.span("We walk you through each part", class_name="small"))),
            rx.el.li(rx.box(rx.el.b("You review and submit"), rx.el.br(),
                            rx.el.span("On the real site. We never submit for you", class_name="small"))),
            rx.el.li(rx.box(rx.el.b("Track it here"), rx.el.br(),
                            rx.el.span(p.after[0], class_name="small"))),
            class_name="steps"), class_name="card"),
        rx.el.h3("Where these rules come from", class_name="h3"),
        rx.box(rx.foreach(d.sources, lambda s: rx.link(s, href=s, is_external=True)), class_name="sources"),
        rx.el.p("Questions? " + p.phone, class_name="small"),
        rx.box(rx.box(rx.cond(
            d.can_apply,
            rx.link("How to get it" if p.group == "tax" else f"Apply for {apply_name(p.name)}",
                    href=f"/apply/{pid}", class_name="btn", underline="none"),
            rx.el.button("Track it in My applications", on_click=AppState.track_existing(pid), class_name="btn"),
        )), class_name="sticky"),
        active="Programs",
    )


# ===================== Application helper (07, 08, 09 adapted) =====================

def doc_check(doc: str):
    on = AppState.checked_docs.contains(doc)
    return rx.el.button(rx.el.span(class_name="box"), rx.el.span(doc), on_click=AppState.toggle_doc(doc),
                        class_name=rx.cond(on, "check on", "check"), role="checkbox", aria_checked=on, type="button")


def copy_row(r: Line):
    return rx.box(rx.box(rx.el.small(r.text), rx.el.b(r.pill)),
                  rx.el.button("Copy", on_click=[rx.set_clipboard(r.pill),
                                                 rx.toast("Copied", duration=1200, position="bottom-center")],
                               class_name="copy", aria_label="Copy " + r.text),
                  class_name="copyrow")


def apply_page(pid: str):
    p = PROGRAMS[pid]
    return page(
        rx.link("‹ " + p.name, href=f"/program/{pid}", class_name="back", underline="none"),
        rx.el.h1("Apply for " + apply_name(p.name) if p.group == "monthly" else "How to get your " + apply_name(p.name),
                 class_name="title"),
        rx.box(rx.el.b("You stay in control. "),
               (f"You fill in and submit the form on {p.site_name} yourself. " if p.group == "monthly" else
                "You or a free tax helper file your return. ")
               + "We never send anything for you, and we don't keep your documents.", class_name="banner"),
        rx.el.h2("1. Get these ready", class_name="h2"),
        rx.box(*[doc_check(doc) for doc in p.documents], class_name="card tight"),
        rx.el.p(AppState.docs_ready, class_name="small"),
        rx.el.h2("2. Your answers, ready to copy", class_name="h2"),
        rx.el.p("From what you told us. Check each one before you use it.", class_name="sub"),
        rx.cond(AppState.prefill.length() > 0,
                rx.box(rx.foreach(AppState.prefill, copy_row), class_name="card tight"),
                rx.box("Answer the quick questions to fill these in.", class_name="need")),
        rx.el.h2("3. " + ("On " + p.site_name if p.group == "monthly" else "Filing"), class_name="h2"),
        rx.box(rx.el.ol(*[rx.el.li(s) for s in p.site_steps], class_name="steps"), class_name="card"),
        rx.el.p("Sites change, so it may look a little different. Stuck? " + p.phone, class_name="small"),
        rx.link(f"Open {p.site_name} ↗", href=p.site_url, is_external=True, class_name="btn ghost",
                underline="none", on_click=AppState.opened_site, style={"margin": "14px 0"}),
        rx.el.h2("4. After you " + ("submit" if p.group == "monthly" else "file"), class_name="h2"),
        rx.box(rx.el.ul(*[rx.el.li(a) for a in p.after], class_name="notes"), class_name="card"),
        rx.el.button("I submitted it" if p.group == "monthly" else "I filed",
                     on_click=AppState.mark_submitted, class_name="btn", style={"margin_top": "16px"}),
        rx.el.button("I'll finish later", on_click=AppState.finish_later, class_name="linkbtn",
                     style={"display": "block", "margin": "14px auto"}),
        active="Programs",
    )


# ===================== 11 My applications =====================

def tracker_row(t: Tracked):
    return rx.fragment(
        rx.box(rx.box(rx.el.b(t.name), rx.cond(t.note != "", rx.el.span(t.note, class_name="small"))),
               rx.box(pill(t.status_text, t.status_kind),
                      rx.el.button(rx.cond(AppState.editing == t.id, "Done", "Update"),
                                   on_click=AppState.edit_app(t.id), class_name="linkbtn",
                                   style={"margin_left": "10px"}, aria_label="Update " + t.name),
                      style={"display": "flex", "align_items": "center"}),
               class_name="trow"),
        rx.cond(AppState.editing == t.id, rx.box(
            rx.el.label(rx.el.span("Where it stands"),
                        rx.el.select(*[rx.el.option(label, value=v) for v, label in TRACK_STATUSES],
                                     value=t.status, on_change=lambda v: AppState.set_app_status(t.id, v),
                                     class_name="input"), class_name="field"),
            rx.el.label(rx.el.span("Next date (interview, due date, visit)"),
                        rx.el.input(type="date", default_value=t.next_date,
                                    on_change=lambda v: AppState.set_app_date(t.id, v), class_name="input"),
                        class_name="field"),
            rx.el.label(rx.el.span("Note to yourself"),
                        rx.el.input(default_value=t.note, on_blur=lambda v: AppState.set_app_note(t.id, v),
                                    placeholder="e.g. Rent proof", class_name="input", max_length=200),
                        class_name="field"),
            rx.box(rx.link("Program page", href=t.href), rx.el.button("Remove", on_click=AppState.remove_app(t.id),
                                                                     class_name="x"),
                   style={"display": "flex", "justify_content": "space-between"}),
            class_name="editbox")),
    )


def date_row(t: Tracked):
    return rx.box(rx.box(t.next_date, class_name="d"),
                  rx.box(rx.el.b(t.name), rx.el.br(), rx.el.span(rx.cond(t.note != "", t.note, t.status_text),
                                                                 class_name="small")),
                  class_name="date")


def applications_page():
    return page(
        rx.el.h1("My applications", class_name="title"),
        rx.box(rx.box(rx.el.b("Got a letter from a program?"),
                      rx.el.p("Take a photo and we'll explain it in plain words and help with next steps.",
                              class_name="small", style={"margin": "4px 0 0"})),
               rx.link("Add a letter", href="/letter", class_name="btn small", underline="none"),
               class_name="card callout"),
        rx.el.h2("Your applications", class_name="h2"),
        rx.cond(AppState.tracked.length() > 0,
                rx.box(rx.foreach(AppState.tracked, tracker_row), class_name="card tight"),
                rx.box(rx.el.p("Nothing here yet. When you start an application, it shows up here so you can "
                               "keep track of what's next.", style={"margin": "0 0 12px"}),
                       rx.link("See my programs", href="/programs", class_name="btn small", underline="none"),
                       class_name="card")),
        rx.cond(AppState.coming_up.length() > 0, rx.fragment(
            rx.el.h2("Coming up", class_name="h2"),
            rx.box(rx.foreach(AppState.coming_up, date_row), class_name="card tight"))),
        rx.el.p("Linked to this browser, with no name or account. Settings has a private link to open it on another device.",
                class_name="small", style={"margin_top": "18px"}),
        active="My applications",
    )


# ===================== Letter explainer =====================

def letter_page():
    L = AppState.letter
    return page(
        rx.link("‹ My applications", href="/applications", class_name="back", underline="none"),
        rx.el.h1("Explain my letter", class_name="title"),
        rx.el.p("Take a photo of a letter from SNAP, MassHealth, child care or another program. "
                "We'll say what it means in plain words and what to do next.", class_name="sub"),
        rx.upload.root(
            rx.box(rx.el.b("Take or choose a photo"), rx.el.br(),
                   rx.el.span("All pages in one photo if you can. Make sure dates are readable.", class_name="small"),
                   class_name="upload"),
            id="letter_photo", accept={"image/*": [".jpg", ".jpeg", ".png", ".heic", ".webp"]}, max_files=1,
            multiple=False, disabled=AppState.letter_loading,
            on_drop=AppState.upload_letter(rx.upload_files(upload_id="letter_photo")),
        ),
        rx.el.details(
            rx.el.summary("Or paste the words instead"),
            rx.el.textarea(value=AppState.letter_text, on_change=AppState.set_letter_text, class_name="input",
                           placeholder="Paste the letter here", aria_label="Letter text",
                           style={"margin_top": "10px"}),
            rx.el.button("Explain it", on_click=AppState.explain_text, class_name="btn small",
                         disabled=AppState.letter_loading, style={"margin_top": "10px"}),
        ),
        rx.el.p("Your photo is read and then thrown away. We don't save it.", class_name="small"),
        rx.cond(AppState.letter_loading, rx.box(rx.spinner(size="2"), "Reading your letter…", class_name="loading",
                                                role="status")),
        rx.cond(AppState.letter_error != "", rx.box(AppState.letter_error, class_name="errbox", role="alert")),
        rx.cond(L.contains("summary"), rx.box(
            rx.cond(L["program_name"] != "", rx.el.span(L["program_name"].to(str), class_name="starthere")),
            rx.el.h2("What it means", class_name="h2", style={"margin_top": "10px"}),
            rx.el.p(L["summary"].to(str)),
            rx.cond(L["why"] != "", rx.fragment(rx.el.h3("Why", class_name="h3"), rx.el.p(L["why"].to(str)))),
            rx.cond(L["deadline"] != "", rx.box(rx.el.b("Important date: "), L["deadline"].to(str),
                                                class_name="warnbox")),
            rx.el.h3("What to do next", class_name="h3"),
            rx.el.ol(rx.foreach(AppState.letter_steps, lambda s: rx.el.li(s)), class_name="steps"),
            rx.cond((L["program"].to(str) != "") & (L["status_text"].to(str) != ""),
                    rx.el.button("Update " + L["program_name"].to(str) + " to “" + L["status_text"].to(str)
                                 + "”", on_click=AppState.apply_letter_status, class_name="btn",
                                 style={"margin_top": "12px"})),
            rx.el.p("This explains the letter; it isn't legal advice. The program's decision is in the letter "
                    "itself.", class_name="small", style={"margin_top": "12px"}),
            rx.el.button("Explain another letter", on_click=AppState.clear_letter, class_name="linkbtn"),
            class_name="card")),
        active="My applications",
    )


# ===================== 15 Help =====================

FAQ = [
    ("Does this app apply for me?",
     "No. We help you find programs, get your papers ready and walk you through the real state site. "
     "You submit it yourself, so nothing happens without you."),
    ("Is this the government?",
     "No. Benefits Agent is a student project. The state programs decide who qualifies. Our estimates come "
     "from their published rules, with links to each source."),
    ("What if I get paid in cash or tips?",
     "Cash and tips count as income. A signed note from whoever pays you, or your own written estimate, "
     "is usually accepted as proof."),
    ("Will applying affect my immigration case?",
     "For most families, using programs like WIC, SNAP for your kids, or health coverage does not count "
     "against you. Rules can be complicated, so ask a free legal aid group before you apply if you're worried."),
    ("I was denied. What now?",
     "Use “Explain my letter” in My applications. Most programs let you appeal by a date on the letter, "
     "and you can reapply if things change. You can also call 2-1-1."),
]


def help_page():
    return page(
        rx.el.h1("Help", class_name="title"),
        rx.box(rx.box(rx.el.b("Talk to a person"),
                      rx.el.p("Mass 211 is free, 24 hours, in many languages.", class_name="small",
                              style={"margin": "4px 0 0"})),
               rx.link("Call 2-1-1", href="tel:211", class_name="btn small", underline="none"),
               class_name="card callout"),
        rx.box(rx.box(rx.el.b("Got a letter?"),
                      rx.el.p("We'll explain it in plain words.", class_name="small", style={"margin": "4px 0 0"})),
               rx.link("Explain a letter", href="/letter", class_name="btn small ghost", underline="none"),
               class_name="card callout"),
        rx.el.h2("Questions", class_name="h2"),
        rx.box(*[rx.el.details(rx.el.summary(q), rx.el.p(a)) for q, a in FAQ], class_name="card tight"),
        rx.el.h2("Your privacy", class_name="h2", id="privacy"),
        rx.box(rx.el.ul(
            rx.el.li("No account and no name. Your answers are saved under a random code on this device."),
            rx.el.li("We never store your documents or letter photos."),
            rx.el.li("We don't share or sell anything."),
            rx.el.li("Delete everything anytime in Settings."),
            class_name="notes"), class_name="card"),
        active="Help",
    )


# ===================== 13 Settings =====================

def switch(on, on_click, label):
    return rx.el.button(class_name=rx.cond(on, "switch on", "switch"), on_click=on_click, role="switch",
                        aria_checked=on, aria_label=label, type="button")


def settings_page():
    return page(
        rx.el.h1("Settings and privacy", class_name="title"),
        rx.el.h2("Language", class_name="h2"),
        rx.box(rx.box(rx.el.span("English"), pill("On", "good"), class_name="setrow"),
               rx.box(rx.el.span("Português"), pill("Coming soon", "muted"), class_name="setrow"),
               rx.box(rx.el.span("Español"), pill("Coming soon", "muted"), class_name="setrow"),
               class_name="card tight"),
        rx.el.h2("Reading", class_name="h2"),
        rx.box(rx.box(rx.el.span("Larger text"), switch(AppState.larger_text == "1", AppState.toggle_large,
                                                         "Larger text"), class_name="setrow"),
               rx.box(rx.el.span("High contrast"), switch(AppState.high_contrast == "1", AppState.toggle_contrast,
                                                           "High contrast"), class_name="setrow"),
               class_name="card tight"),
        rx.el.h2("Use on another device", class_name="h2"),
        rx.box(rx.el.p("This private link opens your answers and applications on another phone or computer. "
                       "Keep it to yourself, like a password.", class_name="small", style={"margin_top": "0"}),
               rx.box("/resume?code=", AppState.resume_code, class_name="codebox"),
               rx.el.button("Copy my private link",
                            on_click=[rx.call_script("navigator.clipboard.writeText(window.location.origin + "
                                                     "'/resume?code=' + " + AppState.resume_code.to_string() + ")"),
                                      rx.toast("Link copied", duration=1500, position="bottom-center")],
                            class_name="btn small ghost", style={"margin_top": "10px"}),
               class_name="card"),
        rx.el.h2("Your data", class_name="h2"),
        rx.box(
            rx.el.p("Deletes your answers, your applications list and your private link from our server. "
                    "This can't be undone.", class_name="small", style={"margin_top": "0"}),
            rx.cond(AppState.deleted, rx.box("Done. Everything is deleted.", class_name="banner", role="status")),
            rx.cond(AppState.confirm_delete,
                    rx.box(rx.el.button("Yes, delete everything", on_click=AppState.delete_everything,
                                        class_name="btn danger"),
                           rx.el.button("Cancel", on_click=AppState.ask_delete, class_name="linkbtn",
                                        style={"display": "block", "margin": "12px auto 0"})),
                    rx.el.button("Delete my data", on_click=AppState.ask_delete, class_name="btn ghost")),
            class_name="card"),
        rx.el.p("Text message reminders are coming soon.", class_name="small"),
        active="Settings",
    )


def resume_page():
    return rx.box(rx.box(top(), rx.el.p("Opening your saved answers…", class_name="sub"), class_name="wrap"),
                  class_name="app")


# ===================== app =====================

PWA_HEAD = [
    rx.el.link(rel="manifest", href="/manifest.json"),
    rx.el.meta(name="theme-color", content="#F7C6EC"),
    rx.el.meta(name="apple-mobile-web-app-capable", content="yes"),
    rx.el.meta(name="mobile-web-app-capable", content="yes"),
    rx.el.meta(name="apple-mobile-web-app-title", content="Benefits Agent"),
    rx.el.meta(name="description", content="Find Massachusetts benefits you may qualify for, and get help "
                                           "applying. Free, private, no account."),
    rx.el.link(rel="apple-touch-icon", href="/icons/apple-touch-icon.png"),
    rx.script("(function () { if (!('serviceWorker' in navigator)) return;"
              " var go = function () { navigator.serviceWorker.register('/sw.js').catch(function () {}); };"
              " if (document.readyState === 'complete') go(); else window.addEventListener('load', go); })();"),
]

app = rx.App(stylesheets=[FONTS, "/styles.css"], style={"body": {"margin": "0"}}, head_components=PWA_HEAD)
app.add_page(start_page, route="/", title="Benefits Agent")
app.add_page(questions_page, route="/questions", title="Quick questions · Benefits Agent")
app.add_page(programs_page, route="/programs", title="Programs · Benefits Agent")
for _pid in ORDER:
    app.add_page(lambda pid=_pid: detail_page(pid), route=f"/program/{_pid}",
                 title=f"{PROGRAMS[_pid].name} · Benefits Agent", on_load=AppState.open_program(_pid))
    app.add_page(lambda pid=_pid: apply_page(pid), route=f"/apply/{_pid}",
                 title=f"Apply: {PROGRAMS[_pid].name} · Benefits Agent", on_load=AppState.open_program(_pid))
app.add_page(applications_page, route="/applications", title="My applications · Benefits Agent")
app.add_page(letter_page, route="/letter", title="Explain my letter · Benefits Agent")
app.add_page(help_page, route="/help", title="Help · Benefits Agent")
app.add_page(settings_page, route="/settings", title="Settings · Benefits Agent")
app.add_page(resume_page, route="/resume", title="Benefits Agent", on_load=AppState.resume)
