"""What each program page says (English): what you get, your time, documents,
what you still do yourself, and the steps on the real site.

Times are the team's estimates from the Figma prototype and interviews.
Sites change, so steps say what to look for, not exact button names.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Program:
    id: str
    name: str
    agency: str
    blurb: str
    you_get: str
    you_get_sub: str
    your_time: str
    apply_by: str
    wait: str
    still_do: str
    group: str                      # "monthly" or "tax"
    site_name: str
    site_url: str
    documents: list[tuple[str, str]] = field(default_factory=list)   # (what, a short note)
    site_steps: list[str] = field(default_factory=list)
    after: list[str] = field(default_factory=list)
    prefill: list[str] = field(default_factory=list)   # which answers the form asks for
    phone: str = ""
    estimate_note: str = "Estimate"          # under the amount on the card
    while_you_wait: str = ""                 # on the Submitted screen


TAX_HELP = ("Free tax help: call 2-1-1 or search \"VITA Massachusetts\" for a free tax site near you. "
            "They file your return for free.")

PROGRAMS: dict[str, Program] = {p.id: p for p in [
    Program(
        id="childcare", name="Child care help",
        agency="Child Care Financial Assistance · Department of Early Education and Care",
        blurb="Helps pay a licensed provider for daycare or after-school care.",
        you_get="Pays your provider", you_get_sub="Parent fee may apply",
        your_time="~15 min", apply_by="Anytime (waitlist)", wait="Waitlist",
        still_do="Keep your info up to date", group="monthly",
        site_name="MyChildCareMA", site_url="https://childcare.mass.gov/families/login",
        documents=[
            ("Photo ID", "A driver's license, state ID or passport"),
            ("Proof of income", "Recent pay stubs. Cash or tips: a signed note from whoever pays you, or your own written estimate"),
            ("Your work or school schedule", "From your job, school or training program"),
            ("Each child's birth certificate", "Or another proof of their age"),
            ("Proof of where you live", "A bill or your lease"),
        ],
        site_steps=[
            "Make a MyMassGov account. You'll need an email address.",
            "Sign in to MyChildCareMA and start a family application.",
            "Add the people in your household.",
            "Add your job or school and your income.",
            "Add your children and the care you need.",
            "Upload photos of your documents.",
            "Review and submit.",
        ],
        after=[
            "The state may call to check your details.",
            "You join the statewide waitlist. When a spot opens, they contact you.",
            "Update your info if your job, pay or address changes, so you keep your place.",
        ],
        prefill=["household", "kids", "income", "pay_type", "activity", "child_care_cost"],
        phone="Call 2-1-1 and ask for child care help",
        while_you_wait="Update MyChildCareMA if your hours or income change, so you keep your place on the list.",
    ),
    Program(
        id="snap", name="SNAP", agency="Department of Transitional Assistance (DTA)",
        blurb="Monthly money for groceries on an EBT card.",
        you_get="Food money", you_get_sub="On an EBT card",
        your_time="~10 min", apply_by="No due date", wait="Up to 30 days",
        still_do="Phone interview", group="monthly",
        site_name="DTA Connect", site_url="https://dtaconnect.eohhs.mass.gov/",
        documents=[
            ("Photo ID", "A driver's license, state ID or passport"),
            ("Proof of income", "The last 4 weeks. Cash or tips: a signed note or your own written estimate"),
            ("Rent and utility bills", "These can raise your amount"),
            ("What you pay for child care", "If you pay for any"),
        ],
        site_steps=[
            "Go to DTA Connect and choose to apply for SNAP. You can start without uploading anything.",
            "Answer the household questions: who lives with you and who buys food together.",
            "Enter your income, rent and utilities, and child care costs.",
            "Submit. Even just your name, address and signature saves your start date.",
            "Upload documents from the DTA Connect app, or send them later.",
        ],
        after=[
            "DTA calls you for a short interview. If you miss it, call DTA to reschedule.",
            "They decide within 30 days, or faster if your income is very low.",
            "Your EBT card comes in the mail.",
        ],
        prefill=["household", "income", "pay_type", "rent", "child_care_cost"],
        phone="DTA Assistance Line: 877-382-2363",
        estimate_note="Estimate · DTA decides the final amount",
        while_you_wait="DTA will call you for a short interview. Keep your phone close, and call them if you miss it.",
    ),
    Program(
        id="wic", name="WIC", agency="Women, Infants and Children Nutrition Program",
        blurb="Food, formula and check-ups for you and your kids under 5.",
        you_get="Food package", you_get_sub="On a WIC card",
        your_time="~10 min", apply_by="No due date", wait="About a week",
        still_do="Clinic visit", group="monthly",
        site_name="Massachusetts WIC", site_url="https://www.mass.gov/orgs/women-infants-children-nutrition-program",
        documents=[
            ("ID for you and each child", "A birth certificate works for kids"),
            ("Proof of where you live", "A bill or your lease"),
            ("Proof of income", "Or your SNAP or MassHealth card or letter"),
        ],
        site_steps=[
            "Open the Massachusetts WIC page and find your local WIC office, or fill in the interest form.",
            "WIC contacts you to set up a visit.",
            "Bring your documents and your kids to the visit.",
        ],
        after=["Your WIC card is loaded at the visit.", "You'll have check-ins every few months."],
        prefill=["household", "kids", "pregnant", "income", "current_benefits"],
        phone="WIC: 800-942-1007",
        while_you_wait="WIC will contact you to set up a visit. Bring your documents and your kids.",
    ),
    Program(
        id="masshealth", name="MassHealth", agency="Massachusetts health coverage",
        blurb="Free or low-cost health insurance for you and your kids.",
        you_get="Health coverage", you_get_sub="Doctor, dental, prescriptions",
        your_time="~20 min", apply_by="Anytime", wait="Varies",
        still_do="Send proof if asked", group="monthly",
        site_name="Massachusetts Health Connector", site_url="https://www.mahealthconnector.org/",
        documents=[
            ("Social Security numbers", "For the people who have them"),
            ("Proof of income", "Pay stubs, or a signed note for cash or tips"),
            ("Immigration documents", "Only if they apply to you"),
        ],
        site_steps=[
            "On the Health Connector site, make an account and start an application for health coverage.",
            "Add the people in your household and who you file taxes with.",
            "Enter your income.",
            "Answer the questions about current coverage and submit.",
        ],
        after=["You'll get a letter saying what you qualify for.",
               "If they ask for proof, send it by the date on the letter."],
        prefill=["household", "kids", "pregnant", "income"],
        phone="MassHealth: 800-841-2900",
        while_you_wait="Watch your mail. If MassHealth asks for proof, send it by the date on the letter.",
    ),
    Program(
        id="heating", name="Heating help", agency="Home Energy Assistance Program (HEAP)",
        blurb="Help with winter heating bills, paid to your fuel company.",
        you_get="Paid to your fuel co.", you_get_sub="Season Nov 1 – Apr 30",
        your_time="~5 min", apply_by="Apr 30", wait="A few weeks",
        still_do="Intake appointment the first time", group="monthly",
        site_name="HEAP application", site_url="https://toapply.org/MassLIHEAP",
        documents=[
            ("Photo ID", "For the person applying"),
            ("Everyone in your household", "Names and birthdays"),
            ("Your heating bill", "The company name and account number"),
            ("Your lease or mortgage statement", "Shows where you live"),
            ("Proof of income", "The last 30 days"),
        ],
        site_steps=[
            "Open the HEAP application, or find your local agency with the Service Provider Locator.",
            "Enter your household, income and heating company.",
            "First time? Your agency sets up an intake appointment.",
        ],
        after=["Payments go straight to your heating company.", "Apply again every year."],
        prefill=["household", "income", "rent"],
        phone="Cold Relief Heatline: 800-632-8175",
        while_you_wait="First time? Your local agency will set up an intake appointment.",
    ),
    Program(
        id="eitc_federal", name="Federal tax refund (EITC)", agency="IRS · Earned Income Tax Credit",
        blurb="A refund for working families when you file taxes, even if you owe nothing.",
        you_get="Tax refund", you_get_sub="Once a year",
        your_time="~1 hr with a tax helper", apply_by="Tax day (mid-April)", wait="About 3 weeks after filing",
        still_do="File your taxes", group="tax",
        site_name="IRS: Earned Income Tax Credit",
        site_url="https://www.irs.gov/credits-deductions/individuals/earned-income-tax-credit-eitc",
        documents=[("Photo ID", "For you, and your spouse if you file together"),
                   ("Social Security numbers", "For you and your kids"),
                   ("Your income for the year", "W-2s, 1099s, or your own record of cash and tips")],
        site_steps=["Find a free tax site (VITA) or file online for free.",
                    "Bring your documents. The helper adds the credit for you."],
        after=[TAX_HELP],
        prefill=["household", "kids", "income"],
        phone="2-1-1",
        estimate_note="Estimate · paid when you file",
        while_you_wait="Refunds usually arrive a few weeks after you file.",
    ),
    Program(
        id="ma_eitc", name="Massachusetts tax refund", agency="Massachusetts Earned Income Tax Credit",
        blurb="Massachusetts adds 40% of your federal credit when you file a state return.",
        you_get="Tax refund", you_get_sub="Once a year",
        your_time="Same visit as your federal taxes", apply_by="Tax day (mid-April)", wait="A few weeks",
        still_do="File a Massachusetts return", group="tax",
        site_name="Massachusetts taxes", site_url="https://www.mass.gov/topics/taxes",
        documents=[("The same papers as your federal return", "You file both at the same visit")],
        site_steps=["File your Massachusetts return at the same time as your federal one."],
        after=[TAX_HELP],
        prefill=["household", "kids", "income"],
        phone="2-1-1",
        estimate_note="Estimate · paid when you file",
        while_you_wait="Refunds usually arrive a few weeks after you file.",
    ),
    Program(
        id="ma_cftc", name="Massachusetts child credit", agency="Child and Family Tax Credit",
        blurb="Money for each child under 13 when you file a Massachusetts return. No income needed.",
        you_get="Tax refund", you_get_sub="Once a year",
        your_time="Same visit as your taxes", apply_by="Tax day (mid-April)", wait="A few weeks",
        still_do="File a Massachusetts return", group="tax",
        site_name="Massachusetts taxes", site_url="https://www.mass.gov/topics/taxes",
        documents=[("Your kids' Social Security numbers", "Or the tax ID numbers they have"),
                   ("Your kids' birthdays", "Each child must be under 13 at the end of the year")],
        site_steps=["File a Massachusetts return, even if you had no income, and list your kids."],
        after=[TAX_HELP],
        prefill=["household", "kids"],
        phone="2-1-1",
        estimate_note="Estimate · paid when you file",
        while_you_wait="Refunds usually arrive a few weeks after you file.",
    ),
]}

# The order cards appear in, within a status (child care first: it's the "Start here").
ORDER = ["childcare", "snap", "wic", "masshealth", "heating", "eitc_federal", "ma_eitc", "ma_cftc"]

# What the tracker can say. Words, not colors.
TRACK_STATUSES = [
    ("not_started", "Not started"),
    ("started", "Started"),
    ("submitted", "Submitted"),
    ("need_more_info", "Need more info"),
    ("in_person", "In-person visit"),
    ("on_waitlist", "On waitlist"),
    ("approved", "Approved"),
    ("not_approved", "Not approved"),
]
TRACK_WORDS = dict(TRACK_STATUSES)


# ---------- screen copy shared by the app and the in-chat preview ----------

# Quick question 2: what proof each kind of pay needs (Figma D02 side panel).
PAY_NEED = [("one_job", "Paycheck", "Your last two pay stubs. A phone photo is fine."),
            ("more_jobs", "More than one job", "One recent stub from each job."),
            ("cash_tips", "Cash or tips", "A signed note from whoever pays you, or your own written estimate."),
            ("not_sure", "Not sure", "That's okay. A rough guess or a range works, and you can change it later.")]

# Side notes for the quick questions, by step (Figma "Why we ask").
QUESTION_NOTES = {
    1: ("Who counts", "Count yourself, your children, and anyone you live with and share food or money with. "
                      "Your answers stay private."),
    3: ("Before taxes", "Cash and tips count. A rough guess is fine. If it changes, give a slow month and a busy month."),
    4: ("Why we ask", "So we can skip steps and not suggest things you already have."),
    5: ("Why we ask", "Many parents have job benefits they don't know about, like a dependent care account. We'll show "
                      "any you might be missing next to your government programs."),
    6: ("Why we ask", "Child care help is for parents who are working, in school or in job training."),
    7: ("Optional", "Rent and child care costs make your food money estimate closer. The citizenship question only "
                    "adds tips. It never changes your results."),
}

# Help screen (Figma 15): common questions.
FAQ = [
    ("What if my income or hours change?",
     "Tell each program you're in, and update your answers here to see if anything new fits. Child care help keeps "
     "your place on the waitlist if you update MyChildCareMA."),
    ("Is my information safe?",
     "There's no account and no name. Your answers are saved under a random code, documents and letter photos are "
     "never stored, and you can delete everything in Settings."),
    ("Does this app apply for me?",
     "No. We find programs, get your answers ready and walk you through the real state site. You submit it yourself, "
     "so nothing happens without you."),
    ("What if I get paid in cash or tips?",
     "Cash and tips count as income. A signed note from whoever pays you, or your own written estimate, is usually "
     "accepted as proof."),
    ("Will applying affect my immigration case?",
     "For most families, using programs like WIC, SNAP for your kids, or health coverage does not count against you. "
     "Rules can be complicated, so ask a free legal aid group if you're worried."),
    ("I was denied. What now?",
     "Use “Explain my letter” in My applications. Most programs let you appeal by a date on the letter, and "
     "you can reapply if things change. You can also call 2-1-1."),
    ("Is this the government?",
     "No. Benefits Agent is a student project. The programs decide who qualifies; our estimates come from their "
     "published rules, with links to each source."),
]
