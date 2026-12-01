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
    documents: list[str] = field(default_factory=list)
    site_steps: list[str] = field(default_factory=list)
    after: list[str] = field(default_factory=list)
    prefill: list[str] = field(default_factory=list)   # which answers the form asks for
    phone: str = ""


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
            "Photo ID",
            "Proof of income: recent pay stubs. Cash or tips: a signed note from whoever pays you, or your own written estimate",
            "Your work or school schedule",
            "Each child's birth certificate or other proof of age",
            "Proof of where you live (a bill or lease)",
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
    ),
    Program(
        id="snap", name="SNAP", agency="Department of Transitional Assistance (DTA)",
        blurb="Monthly money for groceries on an EBT card.",
        you_get="Food money", you_get_sub="On an EBT card",
        your_time="~10 min", apply_by="No due date", wait="Up to 30 days",
        still_do="Phone interview", group="monthly",
        site_name="DTA Connect", site_url="https://dtaconnect.eohhs.mass.gov/",
        documents=[
            "Photo ID",
            "Proof of income for the last 4 weeks. Cash or tips: a signed note or your own written estimate",
            "Rent or mortgage and utility bills (these can raise your amount)",
            "What you pay for child care, if anything",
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
    ),
    Program(
        id="wic", name="WIC", agency="Women, Infants and Children Nutrition Program",
        blurb="Food, formula and check-ups for you and your kids under 5.",
        you_get="Food package", you_get_sub="On a WIC card",
        your_time="~10 min", apply_by="No due date", wait="About a week",
        still_do="Clinic visit", group="monthly",
        site_name="Massachusetts WIC", site_url="https://www.mass.gov/orgs/women-infants-children-nutrition-program",
        documents=[
            "ID for you and each child",
            "Proof of where you live",
            "Proof of income, or your SNAP or MassHealth card or letter",
        ],
        site_steps=[
            "Open the Massachusetts WIC page and find your local WIC office, or fill in the interest form.",
            "WIC contacts you to set up a visit.",
            "Bring your documents and your kids to the visit.",
        ],
        after=["Your WIC card is loaded at the visit.", "You'll have check-ins every few months."],
        prefill=["household", "kids", "pregnant", "income", "current_benefits"],
        phone="WIC: 800-942-1007",
    ),
    Program(
        id="masshealth", name="MassHealth", agency="Massachusetts health coverage",
        blurb="Free or low-cost health insurance for you and your kids.",
        you_get="Health coverage", you_get_sub="Doctor, dental, prescriptions",
        your_time="~20 min", apply_by="Anytime", wait="Varies",
        still_do="Send proof if asked", group="monthly",
        site_name="Massachusetts Health Connector", site_url="https://www.mahealthconnector.org/",
        documents=[
            "Social Security numbers for people who have them",
            "Proof of income",
            "Immigration documents, if they apply to you",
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
    ),
    Program(
        id="heating", name="Heating help", agency="Home Energy Assistance Program (HEAP)",
        blurb="Help with winter heating bills, paid to your fuel company.",
        you_get="Paid to your fuel co.", you_get_sub="Season Nov 1 – Apr 30",
        your_time="~5 min", apply_by="Apr 30", wait="A few weeks",
        still_do="Intake appointment the first time", group="monthly",
        site_name="HEAP application", site_url="https://toapply.org/MassLIHEAP",
        documents=[
            "Photo ID",
            "A list of everyone in your household",
            "Your heating bill (company name and account number)",
            "Your lease or mortgage statement",
            "Proof of income for the last 30 days",
        ],
        site_steps=[
            "Open the HEAP application, or find your local agency with the Service Provider Locator.",
            "Enter your household, income and heating company.",
            "First time? Your agency sets up an intake appointment.",
        ],
        after=["Payments go straight to your heating company.", "Apply again every year."],
        prefill=["household", "income", "rent"],
        phone="Cold Relief Heatline: 800-632-8175",
    ),
    Program(
        id="eitc_federal", name="Federal tax refund (EITC)", agency="IRS · Earned Income Tax Credit",
        blurb="A refund for working families when you file taxes, even if you owe nothing.",
        you_get="Tax refund", you_get_sub="Once a year",
        your_time="~1 hr with a tax helper", apply_by="Tax day (mid-April)", wait="About 3 weeks after filing",
        still_do="File your taxes", group="tax",
        site_name="IRS: Earned Income Tax Credit",
        site_url="https://www.irs.gov/credits-deductions/individuals/earned-income-tax-credit-eitc",
        documents=["Photo ID", "Social Security cards for you and your kids",
                   "W-2s, 1099s, or your own record of cash and tips"],
        site_steps=["Find a free tax site (VITA) or file online for free.",
                    "Bring your documents. The helper adds the credit for you."],
        after=[TAX_HELP],
        prefill=["household", "kids", "income"],
        phone="2-1-1",
    ),
    Program(
        id="ma_eitc", name="Massachusetts tax refund", agency="Massachusetts Earned Income Tax Credit",
        blurb="Massachusetts adds 40% of your federal credit when you file a state return.",
        you_get="Tax refund", you_get_sub="Once a year",
        your_time="Same visit as your federal taxes", apply_by="Tax day (mid-April)", wait="A few weeks",
        still_do="File a Massachusetts return", group="tax",
        site_name="Massachusetts taxes", site_url="https://www.mass.gov/topics/taxes",
        documents=["Same documents as your federal return"],
        site_steps=["File your Massachusetts return at the same time as your federal one."],
        after=[TAX_HELP],
        prefill=["household", "kids", "income"],
        phone="2-1-1",
    ),
    Program(
        id="ma_cftc", name="Massachusetts child credit", agency="Child and Family Tax Credit",
        blurb="Money for each child under 13 when you file a Massachusetts return. No income needed.",
        you_get="Tax refund", you_get_sub="Once a year",
        your_time="Same visit as your taxes", apply_by="Tax day (mid-April)", wait="A few weeks",
        still_do="File a Massachusetts return", group="tax",
        site_name="Massachusetts taxes", site_url="https://www.mass.gov/topics/taxes",
        documents=["Your kids' Social Security numbers or ITINs", "Proof of their ages"],
        site_steps=["File a Massachusetts return, even if you had no income, and list your kids."],
        after=[TAX_HELP],
        prefill=["household", "kids"],
        phone="2-1-1",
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
