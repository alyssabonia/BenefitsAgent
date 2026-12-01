"""Benefits Agent (Reflex). Screens follow the team's Figma (01–15, D01–D05).

Run from the repo root:  reflex run     then open http://localhost:3000
The in-chat preview (preview/page.html) mirrors these screens with the same stylesheet.
"""
import reflex as rx

from benefits.content import FAQ, ORDER, PAY_NEED, PROGRAMS, QUESTION_NOTES as SIDE, TRACK_STATUSES
from benefits.present import ACTIVITIES, CURRENT, JOB, OPTION_SUB, PAY_TYPES, AnswerRow, Card, Line, Tracked, apply_name
from benefits_app.state import STEPS, AppState, ComingUp, NeedsMore

FONTS = ("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600"
         "&family=Newsreader:opsz,wght@6..72,400;6..72,500&display=swap")

TABS = [("Programs", "/programs"), ("My applications", "/applications"), ("Help", "/help"), ("Settings", "/settings")]



# ===================== shared pieces =====================

def top(active: str = ""):
    return rx.box(
        rx.link("Benefits Agent", href="/", class_name="brand", underline="none"),
        rx.box(
            rx.el.nav(*[rx.link(label, href=href, class_name="on" if label == active else "", underline="none")
                        for label, href in TABS], class_name="navlinks", aria_label="Main"),
            rx.link("English ▾", href="/settings", class_name="lang", underline="none",
                    aria_label="Language: English. Change in Settings"),
            class_name="topr"),
        class_name="top",
    )


def tabs(active: str):
    return rx.el.nav(*[rx.link(label, href=href, class_name="on" if label == active else "", underline="none")
                       for label, href in TABS], class_name="tabs", aria_label="Main")


def page(*children, active: str = "", wide: bool = False, show_tabs: bool = True, band=None, extra: str = ""):
    return rx.box(
        band if band is not None else rx.fragment(),
        rx.box(rx.box(*([] if band is not None else [top(active)]), *children,
                      class_name="wrap" + (" wide" if wide else ""), id="top"),
               class_name="sheet" if band is not None else ""),
        tabs(active) if show_tabs else rx.fragment(),
        class_name=AppState.root_class + ("" if show_tabs else " notabs") + (" " + extra if extra else ""),
        on_mount=AppState.on_load,
    )


def pill(text, kind):
    return rx.cond(text != "", rx.el.span(text, class_name="pill dot " + kind))


def fact(label, value):
    return rx.box(rx.el.span(label), rx.el.span(value), class_name="fact")


def sticky(*children):
    return rx.box(rx.box(*children), class_name="sticky")


def back(label, href):
    return rx.link("‹ " + label, href=href, class_name="back", underline="none")


# ===================== 01 Start =====================

def start_page():
    return rx.box(
        rx.box(
            top(),
            rx.box(
                rx.box(rx.el.h1("Help you've earned. We find it, and walk you through the forms.", class_name="hero"),
                       rx.el.p("Answer 6 quick questions, about 3 minutes, to see what you may qualify for. "
                               "No account needed.", class_name="lede", style={"font_size": "17px", "max_width": "560px"}),
                       class_name="s-text"),
                rx.box(rx.box(class_name="card demo", custom_attrs={"data-demo": ""}),
                       rx.el.p("Sample, with Awa's answers. You always check the form and submit it yourself.",
                               class_name="democap"),
                       class_name="s-demo"),
                rx.box(
                    rx.box(rx.el.button("I'm ready", on_click=AppState.start, class_name="btn", style={"min_width": "200px"}),
                           rx.el.p("Free and private · ", rx.link("How we protect your data", href="/help#privacy",
                                                                  class_name="linkbtn"), class_name="startfoot"),
                           class_name="btnrow"),
                    rx.el.p(rx.cond(AppState.has_answers,
                                    rx.fragment(rx.link("Back to my programs", href="/programs", class_name="linkbtn"), " · ")),
                            rx.el.button("See a sample: Awa, 2 kids, $2,140 a month in cash and tips",
                                         on_click=AppState.sample, class_name="linkbtn"),
                            class_name="startfoot", style={"margin_top": "14px"}),
                    class_name="s-act"),
                class_name="split"),
            class_name="wrap wide"),
        class_name=AppState.root_class + " startpage", on_mount=AppState.on_load,
    )


# ===================== 02–03 Quick questions =====================

def option(label, on, on_click, multi=False, sub=None):
    return rx.el.button(
        rx.el.span(class_name="tick" if multi else "radio"),
        rx.el.span(rx.el.span(label, class_name="t"),
                   rx.cond(on, rx.el.span(sub, class_name="s")) if sub else rx.fragment()),
        class_name=rx.cond(on, "opt on", "opt"), on_click=on_click, type="button",
        role="checkbox" if multi else "radio", aria_checked=on)


AGE_OPTIONS = [("0", "Under 1")] + [(str(i), str(i)) for i in range(1, 22)]


def kid_row(age, i):
    return rx.box(
        rx.el.select(*[rx.el.option(label, value=v) for v, label in AGE_OPTIONS],
                     value=age.to_string(), on_change=lambda v: AppState.set_kid_age(i, v), class_name="input",
                     aria_label="Child's age"),
        rx.el.span("years old", class_name="small"),
        rx.el.button("Remove", on_click=AppState.remove_kid(i), class_name="x", type="button"),
        class_name="kid",
    )


def money_input(value, on_change, label):
    return rx.el.label(rx.el.span(label),
                       rx.box(rx.el.input(value=value, on_change=on_change, input_mode="numeric", placeholder="0",
                                          auto_complete="off", class_name="input", aria_label=label),
                              class_name="money"),
                       class_name="field")


def seg(value, choices, on_pick, label):
    return rx.box(*[rx.el.button(t, class_name=rx.cond(value == v, "on", ""), on_click=on_pick(v), type="button",
                                 aria_pressed=value == v) for v, t in choices],
                  class_name="seg", role="group", aria_label=label)


def q_household():
    return rx.fragment(
        rx.el.h1("Who lives with you?", class_name="title"),
        rx.el.p("Count yourself, your kids, and anyone you share money or food with.", class_name="lede"),
        rx.el.h2("Your children", class_name="h3"),
        rx.foreach(AppState.kids_ages, kid_row),
        rx.el.button("+ Add a child", on_click=AppState.add_kid, class_name="btn ghost sm", type="button"),
        rx.el.h2("Everyone in your household, including you", class_name="h3"),
        rx.box(rx.el.button("−", on_click=AppState.set_household(AppState.household_shown - 1), type="button",
                            aria_label="One fewer person"),
               rx.el.b(AppState.household_shown, aria_live="polite"),
               rx.el.button("+", on_click=AppState.set_household(AppState.household_shown + 1), type="button",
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
                rx.box(rx.el.b("What you'll need"), rx.match(AppState.pay_type, *[(k, d) for k, _, d in PAY_NEED], ""),
                       class_name="box")),
    )


def q_income():
    return rx.fragment(
        rx.el.h1("About how much do you get in a month?", class_name="title"),
        rx.el.p("Before taxes. Cash and tips count. A rough guess is fine.", class_name="lede"),
        seg(AppState.income_mode, [("amount", "About the same"), ("range", "It changes"), ("skip", "I'm not sure")],
            AppState.set_income_mode, "How steady is your pay"),
        rx.match(
            AppState.income_mode,
            ("amount", money_input(AppState.income, AppState.set_income, "In a usual month")),
            ("range", rx.box(money_input(AppState.income_low, AppState.set_income_low, "In a slow month"),
                             money_input(AppState.income_high, AppState.set_income_high, "In a busy month"),
                             class_name="pair")),
            rx.box(rx.el.b("That's okay"), "We'll show programs that don't depend on income, and you can add "
                   "a guess anytime to see the rest.", class_name="box"),
        ),
    )


def q_current():
    return rx.fragment(
        rx.el.h1("Do you already get any of these?", class_name="title"),
        rx.el.p("Pick all that apply. This helps us skip steps and avoid suggesting things you already have.",
                class_name="lede"),
        *[option(label, AppState.current_benefits.contains(v), AppState.toggle_current(v), multi=True,
                 sub=OPTION_SUB.get(v)) for v, label in CURRENT],
        rx.cond(AppState.good_news != "", rx.box(rx.el.b("Good news"), AppState.good_news, class_name="box green")),
    )


def q_job():
    return rx.fragment(
        rx.el.h1("Do you get any benefits through your job?", class_name="title"),
        rx.el.p("Things like health insurance or help with child care. Pick all that apply.", class_name="lede"),
        *[option(label, AppState.job_benefits.contains(v), AppState.toggle_job(v), multi=True, sub=OPTION_SUB.get(v))
          for v, label in JOB],
        rx.box(rx.el.b("Why we ask"), SIDE[5][1], class_name="box"),
    )


def q_activity():
    return rx.fragment(
        rx.el.h1("Are you working or in school?", class_name="title"),
        rx.el.p("Pick all that fit.", class_name="lede"),
        *[option(label, AppState.activities.contains(v), AppState.toggle_activity(v), multi=True)
          for v, label in ACTIVITIES],
    )


def q_optional():
    return rx.fragment(
        rx.el.h1("A few more, if you like", class_name="title"),
        rx.el.p("These make your estimates closer. Skip any of them.", class_name="lede"),
        money_input(AppState.rent, AppState.set_rent, "Rent or mortgage plus utilities, a month"),
        money_input(AppState.child_care_cost, AppState.set_child_care_cost, "What you pay for child care, a month"),
        rx.el.h2("Are you married and filing taxes together?", class_name="h3"),
        seg(AppState.married, [("no", "No"), ("yes", "Yes"), ("", "Not sure")], AppState.set_married,
            "Married filing together"),
        rx.el.h2("Is anyone in your home not a U.S. citizen?", class_name="h3"),
        rx.el.p("This only adds tips for your family. It never changes your results.", class_name="small",
                style={"margin": "0 0 4px"}),
        seg(AppState.immigration, [("no", "No"), ("yes", "Yes"), ("skip", "Prefer not to say")],
            AppState.set_immigration, "Citizenship"),
    )


def side_panel():
    pay = rx.el.aside(rx.el.h4("What you'll need"), *[rx.fragment(rx.el.b(t), d) for _, t, d in PAY_NEED],
                      class_name="qside")
    return rx.match(AppState.step, (2, pay),
                    *[(k, rx.el.aside(rx.el.h4(t), d, class_name="qside")) for k, (t, d) in SIDE.items()],
                    rx.el.aside(rx.el.h4("Your answers stay private"), "No account, no name.", class_name="qside"))


def questions_page():
    return rx.box(
        rx.box(
            top(),
            rx.box(
                rx.box(
                    rx.box(rx.el.button("‹ Back", on_click=AppState.back_step, class_name="linkbtn"),
                           rx.el.span(AppState.step_label, " · ",
                                      rx.el.button("Save & exit", on_click=AppState.save_and_exit, class_name="linkbtn",
                                                   style={"text_decoration": "none", "color": "inherit"})),
                           class_name="stepbar"),
                    rx.box(rx.el.i(style={"width": AppState.progress}), class_name="progress", role="progressbar",
                           aria_label="Progress"),
                    rx.match(AppState.step, (1, q_household()), (2, q_pay()), (3, q_income()), (4, q_current()),
                             (5, q_job()), (6, q_activity()), q_optional()),
                    class_name="qmain"),
                side_panel(),
                class_name="qgrid"),
            rx.box(rx.box(
                rx.el.button("‹ Back", on_click=AppState.back_step, class_name="btn ghost backbtn"),
                rx.box(rx.el.button(AppState.next_label, on_click=AppState.next_step, disabled=~AppState.step_ok,
                                    class_name="btn main"),
                       rx.cond((AppState.step == STEPS) & (AppState.return_to == ""),
                               rx.el.p(rx.el.button("Skip the extras and see my programs", on_click=AppState.finish,
                                                    class_name="linkbtn"), class_name="under")),
                       style={"flex": "1", "max_width": "520px", "margin": "0 auto"}),
            ), class_name="sticky qbar"),
            class_name="wrap", id="top"),
        class_name=AppState.root_class + " notabs qpage", on_mount=AppState.on_load,
    )


# ===================== 04 Programs =====================

def program_card(c: Card):
    return rx.box(
        rx.box(rx.cond(c.start_here, rx.el.span("Start here", class_name="chip start")),
               rx.cond(c.status == "maybe", pill(c.status_text, "warn")), class_name="chips"),
        rx.el.div(c.name, class_name="pname"),
        rx.el.p(c.blurb, class_name="blurb"),
        rx.el.p(c.you_get, class_name="get"),
        rx.el.p(c.you_get_sub, class_name="getsub"),
        rx.box(fact("Your time", c.your_time), fact("Apply by", c.apply_by), fact("You'll still do", c.still_do),
               class_name="facts"),
        rx.link(rx.el.span("See details"), rx.el.span("›"), href=c.href, class_name="more", underline="none",
                aria_label="See details for " + c.name),
        class_name="card pcard",
    )


def small_row(c: Card):
    return rx.link(rx.el.span(rx.el.b(c.name), rx.el.span(c.status_text, class_name="small")),
                   rx.el.span("›", aria_hidden="true"), href=c.href, class_name="trow", underline="none")


def hint_card(h: Line):
    return rx.box(rx.box(rx.el.span("From your job", class_name="chip"), class_name="chips"),
                  rx.el.div(h.text, class_name="pname"), rx.el.p(h.pill, class_name="blurb"),
                  rx.el.p("Lowers your taxes", class_name="get"), rx.el.p("Ask your employer to sign you up", class_name="getsub"),
                  rx.box(fact("Your time", "~5 min"), fact("Sign up", "Open enrollment"),
                         fact("You'll still do", "Ask your employer"), class_name="facts"),
                  class_name="card pcard")


def programs_band():
    return rx.box(rx.box(
        top("Programs"),
        rx.cond(AppState.has_answers,
                rx.fragment(rx.el.h1(AppState.headline, class_name="title"), rx.el.p(AppState.summary, class_name="lede"),
                            rx.el.button("Change my answers", on_click=AppState.edit_answers, class_name="linkbtn")),
                rx.fragment(rx.el.h1("Let's see what you may qualify for", class_name="title"),
                            rx.el.p("Answer 6 quick questions first. It takes about 3 minutes.", class_name="lede"))),
        class_name="wrap wide"), class_name="band")


def programs_page():
    return page(
        rx.cond(
            ~AppState.has_answers,
            rx.box(rx.el.button("Start", on_click=AppState.start, class_name="btn", style={"max_width": "420px"}),
                   rx.el.p(rx.el.button("Or see a sample (Awa)", on_click=AppState.sample, class_name="linkbtn"),
                           class_name="under", style={"max_width": "420px"})),
            rx.fragment(
                rx.cond(AppState.monthly_cards.length() > 0,
                        rx.box(rx.foreach(AppState.monthly_cards, program_card), class_name="grid4")),
                rx.cond(AppState.tax_cards.length() > 0, rx.fragment(
                    rx.el.h2("At tax time", class_name="h2s"),
                    rx.el.p("Paid once a year when you file. Free tax helpers can file for you.", class_name="lede"),
                    rx.box(rx.foreach(AppState.tax_cards, program_card), class_name="grid4"))),
                rx.cond(AppState.job_hints.length() > 0, rx.fragment(
                    rx.el.h2("From your job", class_name="h2s"),
                    rx.box(rx.foreach(AppState.job_hints, hint_card), class_name="grid4"))),
                rx.cond(AppState.need_info_cards.length() > 0, rx.fragment(
                    rx.el.h2("We need a bit more to tell", class_name="h2s"),
                    rx.el.p("Add a rough monthly income to check these.", class_name="lede"),
                    rx.box(rx.foreach(AppState.need_info_cards, small_row), class_name="card list"))),
                rx.cond(AppState.already_cards.length() > 0, rx.fragment(
                    rx.el.h2("You already get", class_name="h2s"),
                    rx.box(rx.foreach(AppState.already_cards, small_row), class_name="card list"))),
                rx.cond(AppState.not_now_cards.length() > 0, rx.el.details(
                    rx.el.summary(rx.el.span(rx.el.b("Probably not right now (", AppState.not_now_cards.length(), ")"),
                                             rx.el.span("Things change. If your pay or family changes, check again.",
                                                        class_name="small")),
                                  rx.el.span("›", aria_hidden="true"), class_name="trow", style={"list_style": "none"}),
                    rx.foreach(AppState.not_now_cards, small_row),
                    class_name="card list", style={"margin_top": "22px"})),
                rx.el.p("These are estimates from the state's published rules, not a decision. "
                        "Each program decides when you apply.", class_name="small", style={"margin_top": "24px"}),
            ),
        ),
        active="Programs", wide=True, band=programs_band(),
    )


# ===================== 05 Program detail =====================

def reason_row(r: Line):
    return rx.box(rx.el.span(r.text), pill(r.pill, r.kind), class_name="reason")


def detail_page(pid: str):
    p = PROGRAMS[pid]
    d = AppState.detail
    label = "How to get it" if p.group == "tax" else f"Apply for {apply_name(p.name)}"
    return page(
        back("All programs", "/programs"),
        rx.el.h1(p.name, class_name="title"),
        rx.el.p(p.agency, class_name="lede"),
        rx.box(rx.box(rx.box(rx.el.small("You get"), rx.el.b(rx.cond(d.you_get != "", d.you_get, p.you_get))),
                      rx.box(rx.el.small("Your time"), rx.el.b(p.your_time)),
                      rx.box(rx.el.small("Wait"), rx.el.b(p.wait)), class_name="triad"),
               class_name="card"),
        rx.cond(
            AppState.has_answers,
            rx.fragment(
                rx.el.h2(d.why_title, class_name="h3"),
                rx.box(rx.foreach(d.reasons, reason_row), class_name="card list"),
                rx.cond(d.notes.length() > 0, rx.fragment(
                    rx.el.h2("Good to know", class_name="h3"),
                    rx.el.ul(rx.foreach(d.notes, lambda n: rx.el.li(n)), class_name="notes"))),
                rx.cond(d.out_of_date, rx.box(rx.el.b("These rules may be out of date"),
                                              "Check the source links below.", class_name="box warn")),
            ),
            rx.box(rx.el.b("See if you qualify"), "Answer the quick questions and we'll check this program for you.",
                   class_name="box"),
        ),
        rx.el.h2("What happens next", class_name="h3"),
        rx.box(rx.el.ol(
            rx.el.li(rx.el.span(rx.el.b("Get your documents ready"),
                                rx.el.span(f"{len(p.documents)} thing{'' if len(p.documents) == 1 else 's'}. A phone photo is fine",
                                          class_name="small"))),
            rx.el.li(rx.el.span(rx.el.b("Check your answers"),
                                rx.el.span(f"Ready to copy into {p.site_name}", class_name="small"))),
            rx.el.li(rx.el.span(rx.el.b("You fill in and submit"),
                                rx.el.span("On the real site. We never submit for you", class_name="small"))),
            rx.el.li(rx.el.span(rx.el.b("You join the waitlist" if pid == "childcare" else "Track it here"),
                                rx.el.span(p.after[0], class_name="small"))),
            class_name="steps"), class_name="card"),
        rx.el.h2("Where these rules come from", class_name="h3"),
        rx.foreach(d.sources, lambda s: rx.link(s, href=s, is_external=True, class_name="src")),
        rx.el.p("Questions? " + p.phone, class_name="small"),
        sticky(rx.cond(d.can_apply,
                       rx.link(label, href=f"/apply/{pid}", class_name="btn", underline="none"),
                       rx.el.button("Add it to My applications", on_click=AppState.track_existing, class_name="btn"))),
        active="Programs",
    )


# ===================== 07 / 09 / 10 Applying =====================

def flow(n: int):
    parts = []
    for i, t in ((1, "Documents"), (2, "Your answers"), (3, "Submit")):
        if i > 1:
            parts.append(rx.el.em())
        parts.append(rx.el.span(rx.el.i(str(i)), t, class_name="on" if i == n else ""))
    return rx.box(*parts, class_name="flow", aria_label=f"Step {n} of 3")


def apply_docs_page(pid: str):
    p = PROGRAMS[pid]
    tax = p.group == "tax"
    return page(
        back(p.name, f"/program/{pid}"), flow(1),
        rx.el.h1(f"What you'll need for {apply_name(p.name)}", class_name="title"),
        rx.el.p("Nothing to upload here. " + ("Bring these to your free tax helper, or have them handy if you file "
                                              "online." if tax else f"You'll add these when {p.site_name} asks for them."),
                class_name="lede"),
        rx.box(rx.el.ol(*[rx.el.li(rx.el.span(rx.el.b(t), rx.el.span(d))) for t, d in p.documents], class_name="docs"),
               class_name="card list"),
        rx.box(rx.el.b("We don't keep your documents"), "They go straight to the program when you add them on its site.",
               class_name="box green"),
        sticky(rx.box(rx.link("Continue", href=f"/apply/{pid}/answers", class_name="btn", underline="none"),
                      rx.el.button("I'll finish later", on_click=AppState.finish_later, class_name="btn ghost"),
                      class_name="btnstack")),
        active="Programs",
    )


def answer_row(r: AnswerRow):
    return rx.cond(
        r.kind == "head",
        rx.box(rx.el.span(r.text), rx.el.button("Edit", on_click=AppState.edit_step(r.step), class_name="linkbtn",
                                                aria_label="Edit " + r.text), class_name="qa-head"),
        rx.box(rx.el.span(r.text), rx.el.span(r.value, class_name=rx.cond(r.highlight, "hl", "")),
               rx.el.button("Copy", on_click=[rx.set_clipboard(r.value),
                                              rx.toast("Copied", duration=1200, position="bottom-center")],
                            class_name="copy", aria_label="Copy " + r.text),
               class_name="qa"),
    )


def apply_answers_page(pid: str):
    p = PROGRAMS[pid]
    return page(
        back("Documents", f"/apply/{pid}"), flow(2),
        rx.cond(AppState.income_confirm != "", rx.box(
            rx.box("Benefits Agent", class_name="who"), "Before you copy anything, one thing needs your OK.",
            rx.box(rx.el.p(AppState.income_confirm, class_name="amt"),
                   rx.el.span("Is this your usual monthly income?", class_name="small"),
                   rx.box(rx.el.button("✓ Looks right", on_click=AppState.confirm_income, class_name="btn sm"),
                          rx.el.button("Change it", on_click=AppState.edit_step(3), class_name="btn sm ghost"),
                          class_name="row"),
                   class_name="confirm"),
            class_name="card agent")),
        rx.el.h1("Your answers, ready to copy", class_name="title"),
        rx.el.p(f"{p.site_name} will ask for these. Copy each one, or type it in.", class_name="lede"),
        rx.cond(AppState.answer_rows.length() > 0,
                rx.box(rx.foreach(AppState.answer_rows, answer_row), class_name="card", style={"padding_top": "2px"}),
                rx.box(rx.el.b("Answer the quick questions first"), "Then your answers show up here, ready to copy.",
                       class_name="box")),
        sticky(rx.link("Continue", href=f"/apply/{pid}/submit", class_name="btn", underline="none")),
        active="Programs",
    )


def apply_submit_page(pid: str):
    p = PROGRAMS[pid]
    monthly = p.group == "monthly"
    return page(
        back("Your answers", f"/apply/{pid}/answers"), flow(3),
        rx.el.h1(f"Now, on {p.site_name}" if monthly else "Filing your taxes", class_name="title"),
        rx.box(rx.el.b("You stay in control"),
               (f"You fill in and submit the form on {p.site_name} yourself." if monthly else
                "You or a free tax helper file your return.") + " We never send anything for you.", class_name="box"),
        rx.box(rx.el.ol(*[rx.el.li(rx.el.span(s)) for s in p.site_steps], class_name="steps"), class_name="card"),
        rx.link(f"Open {p.site_name} ↗", href=p.site_url, is_external=True, class_name="btn ghost", underline="none",
                on_click=AppState.opened_site),
        rx.el.p("Sites change, so it may look a little different. Stuck? " + p.phone, class_name="small"),
        sticky(rx.el.button("I submitted it" if monthly else "I filed", on_click=AppState.mark_submitted, class_name="btn"),
               rx.el.p("You submit. We never submit for you.", class_name="under")),
        active="Programs",
    )


def submitted_page(pid: str):
    p = PROGRAMS[pid]
    head = ("Submitted. You're on the waitlist." if pid == "childcare" else
            "Filed. Nice work." if p.group == "tax" else "Submitted. Here's what's next.")
    lede = ("Your credit comes with your refund." if p.group == "tax" else
            f"{p.site_name} has your application for {apply_name(p.name)}. {p.after[0]}")
    n = AppState.next_card
    return page(
        rx.el.h1(head, class_name="title", style={"margin_top": "18px"}),
        rx.el.p(lede, class_name="lede"),
        rx.box(rx.el.b(p.name), pill(AppState.current_status_text, AppState.current_status_kind), class_name="card callout"),
        rx.box(rx.el.b("While you wait"), p.while_you_wait, class_name="box"),
        rx.cond(n.id != "", rx.box(rx.el.b("Next up: ", n.name),
                                   rx.el.p("About ", AppState.next_time, ". We'll reuse what you already told us.",
                                           class_name="small", style={"margin": "2px 0 0"}),
                                   class_name="card")),
        sticky(rx.box(
            rx.cond(n.id != "", rx.link(AppState.next_button, href="/apply/" + n.id, class_name="btn", underline="none")),
            rx.link("Go to My applications", href="/applications", class_name=rx.cond(n.id != "", "btn ghost", "btn"),
                    underline="none"),
            class_name="btnstack")),
        active="My applications",
    )


# ===================== 11 / 12 My applications =====================

def needs_card(n: NeedsMore):
    return rx.box(rx.el.b(n.name, " needs one more thing from you.", style={"font_size": "16px"}),
                  rx.box(rx.el.span(rx.el.b(n.note), rx.cond(n.due != "", rx.el.span(n.due, class_name="due"))),
                         rx.link("Update", href="/applications/" + n.id, class_name="btn sm", underline="none"),
                         class_name="callout", style={"margin_top": "10px"}),
                  class_name="card")


def tracker_row(t: Tracked):
    return rx.link(rx.el.span(rx.el.b(t.name), rx.el.span(t.note, class_name="small")),
                   pill(t.status_text, t.status_kind), href="/applications/" + t.id, class_name="trow", underline="none")


def date_row(c: ComingUp):
    return rx.box(rx.el.span(rx.el.small(c.month), rx.el.b(c.day), class_name="d"), rx.el.span(c.text),
                  class_name=rx.cond(c.soon, "date soon", "date"))


def applications_page():
    return page(
        rx.el.h1(AppState.greeting, class_name="title"),
        rx.foreach(AppState.needs_more, needs_card),
        rx.box(rx.el.span(rx.el.b("Got a letter from a program?"),
                          rx.el.p("Take a photo and we'll explain it in plain words and help with next steps.")),
               rx.link("Add a letter", href="/letter", class_name="btn sm", underline="none"), class_name="card callout"),
        rx.el.h2("Your applications", class_name="h3"),
        rx.cond(AppState.tracked.length() > 0,
                rx.box(rx.foreach(AppState.tracked, tracker_row), class_name="card list"),
                rx.box(rx.el.p("Nothing here yet. When you start an application, it shows up here so you can keep "
                               "track of what's next.", style={"margin": "0 0 12px"}),
                       rx.link("See my programs", href="/programs", class_name="btn sm", underline="none"),
                       class_name="card")),
        rx.cond(AppState.coming_up.length() > 0, rx.fragment(
            rx.el.h2("Coming up", class_name="h3"),
            rx.box(rx.foreach(AppState.coming_up, date_row), class_name="card list"))),
        rx.el.p("Linked to this browser, with no name or account. Settings has a private link to open it on "
                "another device.", class_name="small", style={"margin_top": "18px"}),
        active="My applications",
    )


def app_page(pid: str):
    p = PROGRAMS[pid]
    a = AppState.app_row
    return page(
        back("My applications", "/applications"),
        rx.box(rx.el.h1(p.name, class_name="title"),
               pill(AppState.current_status_text, AppState.current_status_kind), class_name="callout"),
        rx.el.p(p.agency, class_name="lede"),
        rx.box(rx.box(rx.box(rx.el.small("Last update"), rx.el.b(a["added"].to(str))),
                      rx.box(rx.el.small("Estimate"), rx.el.b(AppState.app_estimate)),
                      rx.box(rx.el.small("Decision"), rx.el.b(p.wait)), class_name="triad"),
               class_name="card"),
        rx.el.h2("Where it stands", class_name="h3"),
        rx.box(
            rx.el.label(rx.el.span("Status"),
                        rx.el.select(*[rx.el.option(label, value=v) for v, label in TRACK_STATUSES],
                                     value=AppState.current_status, on_change=lambda v: AppState.set_app_status(pid, v),
                                     class_name="input"),
                        class_name="field", style={"margin_top": "0"}),
            rx.el.label(rx.el.span("Next date (interview, due date, visit)"),
                        rx.el.input(type="date", value=a["next_date"].to(str),
                                    on_change=lambda v: AppState.set_app_date(pid, v), class_name="input"),
                        class_name="field"),
            rx.el.label(rx.el.span("Note to yourself"),
                        rx.el.input(default_value=a["note"].to(str), key=a["note"].to(str),
                                    on_blur=lambda v: AppState.set_app_note(pid, v), placeholder="e.g. Rent proof",
                                    class_name="input", max_length=200),
                        class_name="field", style={"margin_bottom": "0"}),
            class_name="card"),
        rx.el.h2("What happens next", class_name="h3"),
        rx.box(rx.el.ul(*[rx.el.li(x) for x in p.after], class_name="notes"), class_name="card"),
        rx.box(rx.link("Program page", href=f"/program/{pid}", class_name="linkbtn"),
               rx.cond(AppState.confirm_remove,
                       rx.el.span(rx.el.button("Yes, remove it", on_click=AppState.remove_app, class_name="btn sm danger"),
                                  " ", rx.el.button("Cancel", on_click=AppState.ask_remove, class_name="linkbtn")),
                       rx.el.button("Remove from my list", on_click=AppState.ask_remove, class_name="linkbtn")),
               class_name="callout", style={"margin_top": "16px"}),
        active="My applications",
    )


# ===================== Letter explainer =====================

def letter_page():
    L = AppState.letter
    return page(
        back("My applications", "/applications"),
        rx.el.h1("Explain my letter", class_name="title"),
        rx.el.p("Take a photo of a letter from SNAP, MassHealth, child care or another program. We'll say what it "
                "means in plain words and what to do next.", class_name="lede"),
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
                           placeholder="Paste the letter here", aria_label="Letter text", style={"margin_top": "10px"}),
            rx.el.button("Explain it", on_click=AppState.explain_text, class_name="btn sm",
                         disabled=AppState.letter_loading, style={"margin_top": "10px"}),
            class_name="qrow", style={"border": "0"},
        ),
        rx.el.p("Your photo is read and then thrown away. We don't save it.", class_name="small"),
        rx.cond(AppState.letter_loading, rx.box(rx.spinner(size="2"), "Reading your letter…", class_name="loading",
                                                role="status")),
        rx.cond(AppState.letter_error != "", rx.box(AppState.letter_error, class_name="box warn", role="alert")),
        rx.cond(L.contains("summary"), rx.box(
            rx.cond(L["program_name"].to(str) != "",
                    rx.box(rx.el.span(L["program_name"].to(str), class_name="chip start"), class_name="chips")),
            rx.el.h2("What it means", class_name="h3", style={"margin_top": "4px"}),
            rx.el.p(L["summary"].to(str), style={"margin": "0"}),
            rx.cond(L["why"].to(str) != "", rx.fragment(rx.el.h2("Why", class_name="h3"), rx.el.p(L["why"].to(str)))),
            rx.cond(L["deadline"].to(str) != "", rx.box(rx.el.b("Important date"), L["deadline"].to(str),
                                                        class_name="box warn")),
            rx.el.h2("What to do next", class_name="h3"),
            rx.el.ol(rx.foreach(AppState.letter_steps, lambda s: rx.el.li(rx.el.span(s))), class_name="steps"),
            rx.cond(AppState.letter_can_update,
                    rx.el.button("Update " + L["program_name"].to(str) + " to “" + L["status_text"].to(str) + "”",
                                 on_click=AppState.apply_letter_status, class_name="btn", style={"margin_top": "12px"})),
            rx.el.p("This explains the letter. It isn't legal advice; the program's decision is in the letter itself.",
                    class_name="small", style={"margin_top": "12px"}),
            rx.el.button("Explain another letter", on_click=AppState.clear_letter, class_name="linkbtn"),
            class_name="card")),
        active="My applications",
    )


# ===================== 15 Help =====================



def help_page():
    return page(
        rx.el.h1("Help", class_name="title"),
        rx.box(
            rx.box(rx.el.b("Talk to a person", style={"font_size": "16px"}),
                   rx.el.p("Call 2-1-1 to reach Mass 211. It's free, available in many languages, and they can connect "
                           "you with someone who helps with applications.", class_name="small",
                           style={"margin": "6px 0 12px"}),
                   rx.link("Call 2-1-1", href="tel:211", class_name="btn sm", underline="none"), class_name="card"),
            rx.box(rx.el.b("Got a letter?", style={"font_size": "16px"}),
                   rx.el.p("Take a photo and we'll explain it in plain words, with next steps.", class_name="small",
                           style={"margin": "6px 0 12px"}),
                   rx.link("Explain a letter", href="/letter", class_name="btn sm ghost", underline="none"),
                   class_name="card"),
            class_name="grid3"),
        rx.el.h2("Common questions", class_name="h3"),
        rx.box(*[rx.el.details(rx.el.summary(q), rx.el.p(a), class_name="qrow") for q, a in FAQ], class_name="card list"),
        rx.el.h2("How we protect your data", class_name="h3", id="privacy"),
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
        rx.el.h2("Language", class_name="h3"),
        rx.box(rx.box(rx.el.span("English"), rx.el.span("✓", class_name="check", aria_label="Selected"), class_name="setrow"),
               rx.box(rx.el.span("Português"), rx.el.span("Coming soon", class_name="small"), class_name="setrow"),
               rx.box(rx.el.span("Español"), rx.el.span("Coming soon", class_name="small"), class_name="setrow"),
               class_name="card list"),
        rx.el.h2("Display", class_name="h3"),
        rx.box(rx.box(rx.el.span("Larger text"), switch(AppState.larger_text == "1", AppState.toggle_large, "Larger text"),
                      class_name="setrow"),
               rx.box(rx.el.span("High contrast"),
                      switch(AppState.high_contrast == "1", AppState.toggle_contrast, "High contrast"), class_name="setrow"),
               rx.box(rx.el.span("Dark mode"),
                      rx.box(seg(AppState.scheme, [("", "Auto"), ("light", "Off"), ("dark", "On")], AppState.set_scheme,
                                 "Dark mode"), style={"min_width": "230px"}),
                      class_name="setrow"),
               class_name="card list"),
        rx.el.h2("Texts", class_name="h3"),
        rx.box(rx.box(rx.el.span("Text me when something needs my OK",
                                 rx.el.small("Coming soon. For now, reminders show in My applications.")),
                      class_name="setrow"), class_name="card list"),
        rx.el.h2("Use on another device", class_name="h3"),
        rx.box(rx.el.p("This private link opens your answers and applications on another phone or computer. "
                       "Keep it to yourself, like a password.", class_name="small", style={"margin_top": "0"}),
               rx.box("/resume?code=", AppState.resume_code, class_name="codebox"),
               rx.el.button("Copy my private link",
                            on_click=[rx.call_script("navigator.clipboard.writeText(window.location.origin + "
                                                     "'/resume?code=' + " + AppState.resume_code.to_string() + ")"),
                                      rx.toast("Link copied", duration=1500, position="bottom-center")],
                            class_name="btn sm ghost", style={"margin_top": "10px"}),
               class_name="card"),
        rx.el.h2("Your data", class_name="h3"),
        rx.box(
            rx.el.p("Deletes your answers, your applications list and your private link from our server. "
                    "This can't be undone.", class_name="small", style={"margin_top": "0"}),
            rx.cond(AppState.deleted, rx.box(rx.el.b("Done"), "Everything is deleted.", class_name="box green",
                                             role="status")),
            rx.cond(AppState.confirm_delete,
                    rx.box(rx.el.button("Yes, delete everything", on_click=AppState.delete_everything,
                                        class_name="btn danger"),
                           rx.el.button("Cancel", on_click=AppState.ask_delete, class_name="btn ghost"),
                           class_name="btnstack"),
                    rx.el.button("Delete my data", on_click=AppState.ask_delete, class_name="btn ghost")),
            class_name="card"),
        rx.box(rx.link(rx.el.span("How we protect your data",
                                  rx.el.small("No account, no name, no documents stored. We never send anything "
                                              "without your OK.")),
                       rx.el.span("›", aria_hidden="true"), href="/help#privacy", class_name="setrow",
                       underline="none"),
               class_name="card list"),
        active="Settings",
    )


def resume_page():
    return rx.box(rx.box(top(), rx.el.p("Opening your saved answers…", class_name="lede"), class_name="wrap"),
                  class_name="app")


# ===================== app =====================

PWA_HEAD = [
    rx.el.link(rel="manifest", href="/manifest.json"),
    rx.el.meta(name="theme-color", content="#FBC4EE"),
    rx.el.meta(name="apple-mobile-web-app-capable", content="yes"),
    rx.el.meta(name="mobile-web-app-capable", content="yes"),
    rx.el.meta(name="apple-mobile-web-app-title", content="Benefits Agent"),
    rx.el.meta(name="description", content="Find Massachusetts benefits you may qualify for, and get help "
                                           "applying. Free, private, no account."),
    rx.el.link(rel="apple-touch-icon", href="/icons/apple-touch-icon.png"),
    rx.script(src="/demo.js"),
    rx.script("(function () { if (!('serviceWorker' in navigator)) return;"
              " var go = function () { navigator.serviceWorker.register('/sw.js').catch(function () {}); };"
              " if (document.readyState === 'complete') go(); else window.addEventListener('load', go); })();"),
]

app = rx.App(stylesheets=[FONTS, "/styles.css"], style={"body": {"margin": "0"}}, head_components=PWA_HEAD)
app.add_page(start_page, route="/", title="Benefits Agent")
app.add_page(questions_page, route="/questions", title="Quick questions · Benefits Agent")
app.add_page(programs_page, route="/programs", title="Programs · Benefits Agent")
for _pid in ORDER:
    _name = PROGRAMS[_pid].name
    _open = AppState.open_program(_pid)
    app.add_page(lambda pid=_pid: detail_page(pid), route=f"/program/{_pid}", title=f"{_name} · Benefits Agent",
                 on_load=_open)
    app.add_page(lambda pid=_pid: apply_docs_page(pid), route=f"/apply/{_pid}",
                 title=f"What you'll need: {_name} · Benefits Agent", on_load=_open)
    app.add_page(lambda pid=_pid: apply_answers_page(pid), route=f"/apply/{_pid}/answers",
                 title=f"Your answers: {_name} · Benefits Agent", on_load=_open)
    app.add_page(lambda pid=_pid: apply_submit_page(pid), route=f"/apply/{_pid}/submit",
                 title=f"Submit: {_name} · Benefits Agent", on_load=_open)
    app.add_page(lambda pid=_pid: submitted_page(pid), route=f"/submitted/{_pid}",
                 title=f"Submitted: {_name} · Benefits Agent", on_load=_open)
    app.add_page(lambda pid=_pid: app_page(pid), route=f"/applications/{_pid}",
                 title=f"{_name} · My applications · Benefits Agent", on_load=AppState.open_app(_pid))
app.add_page(applications_page, route="/applications", title="My applications · Benefits Agent")
app.add_page(letter_page, route="/letter", title="Explain my letter · Benefits Agent")
app.add_page(help_page, route="/help", title="Help · Benefits Agent")
app.add_page(settings_page, route="/settings", title="Settings · Benefits Agent")
app.add_page(resume_page, route="/resume", title="Benefits Agent", on_load=AppState.resume)
