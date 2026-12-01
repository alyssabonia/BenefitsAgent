"""End-to-end: start the real app, open it in a headless browser, and use every screen
like Awa would (the Figma persona), on a phone and a laptop, in light and dark.

Run with:   BENEFITS_E2E=1 python -m pytest tests/e2e -q
Needs:      pip install playwright && python -m playwright install chromium
Uses a throwaway database, so your own data is never touched. If the app is already
running on the test ports (BENEFITS_E2E_FRONT/BACK), the tests use it.
"""
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

if not os.environ.get("BENEFITS_E2E"):
    pytest.skip("browser tests are opt-in: set BENEFITS_E2E=1", allow_module_level=True)
playwright = pytest.importorskip("playwright.sync_api")
expect = playwright.expect

ROOT = Path(__file__).resolve().parents[2]
FRONT, BACK = int(os.environ.get("BENEFITS_E2E_FRONT", 3040)), int(os.environ.get("BENEFITS_E2E_BACK", 8040))
BASE = f"http://localhost:{FRONT}"
LOG = Path(os.environ.get("BENEFITS_E2E_LOG", "/tmp/benefits_e2e_app.log"))
CONTRAST_JS = (Path(__file__).parent / "contrast.js").read_text()


def _open(port):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) == 0


@pytest.fixture(scope="session")
def server(tmp_path_factory):
    env = dict(os.environ, BENEFITS_DB_PATH=str(tmp_path_factory.mktemp("db") / "e2e.db"))
    env.pop("GEMINI_API_KEY", None)
    proc = None
    if not _open(FRONT):
        proc = subprocess.Popen([sys.executable, "-m", "reflex", "run", "--frontend-port", str(FRONT),
                                 "--backend-port", str(BACK)], cwd=ROOT, env=env,
                                stdout=open(LOG, "w"), stderr=subprocess.STDOUT)
        deadline = time.time() + 420
        while not (_open(FRONT) and _open(BACK)):
            if time.time() > deadline or proc.poll() is not None:
                proc.kill()
                pytest.fail("app didn't start; see " + str(LOG))
            time.sleep(2)
        time.sleep(3)
    yield BASE
    if proc:
        proc.terminate()
        try:
            proc.wait(20)
        except subprocess.TimeoutExpired:
            proc.kill()


@pytest.fixture
def browser(server):
    with playwright.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def new_page(browser, width=390, height=844, **kw):
    page = browser.new_context(viewport={"width": width, "height": height}, **kw).new_page()
    page.set_default_timeout(20000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.errors = errors
    return page


@pytest.fixture
def phone(browser):
    page = new_page(browser)
    yield page
    assert page.errors == [], page.errors


def fits(page):
    assert page.evaluate("document.documentElement.scrollWidth") <= page.viewport_size["width"]


def readable(page):
    bad = page.evaluate(CONTRAST_JS)
    assert bad == [], bad


def answer_awa(page, extras=False):
    page.goto(BASE + "/")
    page.get_by_role("button", name="I'm ready").click()
    expect(page.get_by_role("heading", name="Who lives with you?")).to_be_visible()
    page.get_by_role("button", name="+ Add a child").click()
    page.get_by_role("button", name="+ Add a child").click()
    ages = page.get_by_label("Child's age")
    ages.nth(0).select_option("7")
    ages.nth(1).select_option("3")
    expect(page.locator(".stepper b")).to_have_text("3")
    page.get_by_role("button", name="Continue").click()
    page.get_by_role("radio", name="Cash or tips").click()
    expect(page.locator(".box", has_text="a signed note from whoever pays you")).to_be_visible()
    page.get_by_role("button", name="Continue").click()
    page.get_by_label("In a usual month").fill("2140")
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_role("heading", name="Do you already get any of these?")).to_be_visible()
    page.get_by_role("button", name="Continue").click()
    page.get_by_role("checkbox", name=re.compile("^Dependent care")).click()
    page.get_by_role("button", name="Continue").click()
    page.get_by_role("checkbox", name="Working").click()
    if extras:
        page.get_by_role("button", name="Continue").click()
        page.get_by_label("Rent or mortgage plus utilities, a month").fill("1250")
        page.get_by_role("button", name="See my programs").click()
    else:
        page.get_by_role("button", name="Skip the extras and see my programs").click()
    expect(page.get_by_role("heading", name=re.compile("you may qualify for"))).to_be_visible()


def test_start_screen_animation(browser):
    page = new_page(browser)
    page.goto(BASE + "/")
    expect(page.locator("[data-demo] .chip.navy")).to_have_text("MyChildCareMA · Child care help")
    expect(page.locator("[data-demo] .dtag.on").first).to_be_visible(timeout=6000)    # a field got filled
    fits(page)
    readable(page)
    calm = new_page(browser, reduced_motion="reduce")
    calm.goto(BASE + "/")
    expect(calm.locator("[data-demo] .dstatus")).to_have_text("Ready for you to check")


def test_questions_guard_and_good_news(phone):
    phone.goto(BASE + "/")
    phone.get_by_role("button", name="I'm ready").click()
    phone.get_by_role("button", name="One fewer person").click()
    expect(phone.locator(".stepper b")).to_have_text("1")                        # never below 1
    phone.get_by_role("button", name="Continue").click()
    expect(phone.get_by_role("button", name="Continue")).to_be_disabled()        # pay type not picked yet
    phone.get_by_role("radio", name="A paycheck from one job").click()
    phone.get_by_role("button", name="Continue").click()
    phone.get_by_label("In a usual month").fill("abc$1,5x00")
    expect(phone.get_by_label("In a usual month")).to_have_value("1500")
    phone.get_by_role("button", name="Continue").click()
    phone.get_by_role("checkbox", name=re.compile("^MassHealth")).click()
    expect(phone.get_by_text("Health insurance through the state")).to_be_visible()
    expect(phone.locator(".box.green")).to_contain_text("MassHealth")
    phone.get_by_role("checkbox", name="None of these").click()
    expect(phone.locator(".box.green")).to_have_count(0)
    fits(phone)


def test_programs_match_figma(phone):
    answer_awa(phone)
    expect(phone.get_by_role("heading", name="Based on your answers, you may qualify for 8 programs.")).to_be_visible()
    snap = phone.locator(".pcard", has_text="SNAP").first
    expect(snap.locator(".get")).to_have_text("$359–$590 / month")
    expect(snap.locator(".getsub")).to_have_text("Estimate · DTA decides the final amount")
    expect(phone.locator(".chip.start")).to_have_count(1)
    expect(phone.locator(".pcard .pill")).to_have_count(0)        # likely programs carry no pill, as in Figma
    expect(phone.get_by_role("heading", name="At tax time")).to_be_visible()
    expect(phone.get_by_role("heading", name="From your job")).to_be_visible()
    fits(phone)
    readable(phone)


def test_detail_apply_submit_track(phone):
    answer_awa(phone)
    phone.get_by_label("See details for Child care help").click()
    expect(phone.get_by_role("heading", name="Why you qualify")).to_be_visible()
    expect(phone.get_by_text("Your children are under 13.")).to_be_visible()
    expect(phone.locator(".reason .pill", has_text="Qualified").first).to_be_visible()
    readable(phone)
    phone.get_by_role("link", name="Apply for child care help").click()
    expect(phone.get_by_role("heading", name="What you'll need for child care help")).to_be_visible()
    phone.get_by_role("link", name="Continue").click()
    expect(phone.get_by_text("one thing needs your OK")).to_be_visible()
    phone.get_by_role("button", name="Change it").click()
    expect(phone.get_by_role("heading", name="About how much do you get in a month?")).to_be_visible()
    phone.get_by_label("In a usual month").fill("2200")
    phone.get_by_role("button", name="Save and go back").click()
    expect(phone.locator(".amt")).to_have_text("$2,200 a month")
    phone.get_by_role("button", name="✓ Looks right").click()
    expect(phone.get_by_text("one thing needs your OK")).to_have_count(0)
    expect(phone.locator(".qa", has_text="Children's ages")).to_contain_text("7, 3")
    fits(phone)
    readable(phone)
    phone.get_by_role("link", name="Continue").click()
    expect(phone.get_by_role("heading", name="Now, on MyChildCareMA")).to_be_visible()
    phone.get_by_role("button", name="I submitted it").click()
    expect(phone.get_by_role("heading", name="Submitted. You're on the waitlist.")).to_be_visible()
    expect(phone.locator(".pill", has_text="On waitlist")).to_be_visible()
    expect(phone.get_by_text("Next up: SNAP")).to_be_visible()
    phone.get_by_role("link", name="Start SNAP application").click()
    phone.get_by_role("button", name="I'll finish later").click()
    expect(phone.get_by_role("heading", name=re.compile("^Good"))).to_be_visible()
    phone.locator(".trow", has_text="SNAP").click()
    phone.get_by_label("Status").select_option("need_more_info")
    phone.get_by_label("Next date (interview, due date, visit)").fill("2030-01-15")
    phone.get_by_label("Note to yourself").fill("Rent proof")
    phone.get_by_label("Note to yourself").blur()
    expect(phone.locator(".pill", has_text="Need more info")).to_be_visible()
    phone.get_by_role("link", name="‹ My applications").click()
    expect(phone.get_by_text("SNAP needs one more thing from you.")).to_be_visible()
    expect(phone.get_by_text("Due Jan 15")).to_be_visible()
    expect(phone.get_by_role("heading", name="Coming up")).to_be_visible()
    readable(phone)
    phone.get_by_role("link", name="Update").click()
    phone.get_by_role("button", name="Remove from my list").click()
    phone.get_by_role("button", name="Yes, remove it").click()
    expect(phone.locator(".trow", has_text="SNAP")).to_have_count(0)
    expect(phone.locator(".trow", has_text="Child care help")).to_have_count(1)


def test_letter_without_key_explains_plainly(phone):
    phone.goto(BASE + "/letter")
    phone.get_by_text("Or paste the words instead").click()
    phone.get_by_label("Letter text").fill("Your SNAP application was denied.")
    phone.get_by_role("button", name="Explain it").click()
    expect(phone.get_by_role("alert")).to_contain_text("isn't set up yet")


def test_help_and_settings(phone):
    phone.goto(BASE + "/help")
    phone.get_by_text("Is my information safe?").click()
    expect(phone.get_by_text("There's no account and no name.")).to_be_visible()
    readable(phone)
    phone.locator(".tabs").get_by_role("link", name="Settings").click()
    phone.get_by_role("switch", name="Larger text").click()
    expect(phone.locator(".app").first).to_have_class(re.compile("large"))
    phone.get_by_role("switch", name="Larger text").click()
    phone.get_by_role("group", name="Dark mode").get_by_role("button", name="On").click()
    expect(phone.locator(".app").first).to_have_class(re.compile("scheme-dark"))
    readable(phone)
    phone.get_by_role("group", name="Dark mode").get_by_role("button", name="Auto").click()
    phone.get_by_role("switch", name="High contrast").click()
    readable(phone)
    phone.get_by_role("switch", name="High contrast").click()


def test_resume_link_and_delete(browser):
    first = new_page(browser)
    answer_awa(first)
    code = first.locator("body").evaluate("() => document.cookie.match(/ba_uid=([0-9a-f]{32})/)[1]")
    other = new_page(browser)                      # a different browser: no cookie
    other.goto(BASE + f"/resume?code={code}")
    expect(other.get_by_role("heading", name=re.compile("you may qualify for 8 programs"))).to_be_visible()
    other.goto(BASE + "/resume?code=not-a-code")
    expect(other).to_have_url(BASE + "/")
    first.goto(BASE + "/settings")
    first.get_by_role("button", name="Delete my data").click()
    first.get_by_role("button", name="Yes, delete everything").click()
    expect(first.get_by_text("Everything is deleted.")).to_be_visible()
    first.goto(BASE + "/programs")
    expect(first.get_by_role("heading", name="Let's see what you may qualify for")).to_be_visible()
    other.goto(BASE + f"/resume?code={code}")                 # the old link no longer opens anything
    expect(other).to_have_url(BASE + "/")


@pytest.mark.parametrize("width", [390, 700, 1280])
def test_every_screen_fits_and_reads(browser, width):
    page = new_page(browser, width=width, height=900)
    answer_awa(page, extras=True)
    for path in ["/", "/programs", "/program/snap", "/apply/snap", "/apply/snap/answers", "/apply/snap/submit",
                 "/applications", "/letter", "/help", "/settings", "/program/ma_cftc", "/apply/eitc_federal"]:
        page.goto(BASE + path)
        page.wait_for_timeout(400)
        fits(page)
        readable(page)
    dark = new_page(browser, width=width, height=900, color_scheme="dark")
    answer_awa(dark)
    for path in ["/", "/programs", "/program/childcare", "/apply/childcare/answers", "/help"]:
        dark.goto(BASE + path)
        dark.wait_for_timeout(400)
        readable(dark)
    assert page.errors == [] and dark.errors == []


def test_laptop_layout(browser):
    page = new_page(browser, width=1280, height=900)
    answer_awa(page)
    expect(page.locator(".navlinks")).to_be_visible()
    expect(page.locator(".tabs")).to_be_hidden()
    first_row = page.locator(".grid4").first.locator(".pcard")
    tops = {round(first_row.nth(i).bounding_box()["y"]) for i in range(4)}
    assert len(tops) == 1                                     # four cards in a row, as in Figma D05
    page.goto(BASE + "/questions")
    expect(page.locator(".qside")).to_be_visible()
