"""End-to-end: start the real app, open it in a headless browser, and go through the
main flow like Awa would (the Figma persona), on a phone and a laptop.

Run with:   BENEFITS_E2E=1 python -m pytest tests/e2e -q
Needs:      pip install playwright && python -m playwright install chromium
Uses a throwaway database, so your own data is never touched.
"""
import os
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
def phone(server):
    with playwright.sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.set_default_timeout(30000)
        yield page
        browser.close()


def answer_awa(page):
    page.goto(BASE + "/")
    page.get_by_role("button", name="I'm ready").click()
    expect(page.get_by_role("heading", name="Who lives with you?")).to_be_visible()
    page.get_by_role("button", name="+ Add a child").click()
    page.get_by_role("button", name="+ Add a child").click()
    ages = page.get_by_label("Child's age")
    ages.nth(0).select_option("7")
    ages.nth(1).select_option("3")
    page.get_by_role("button", name="Continue").click()
    page.get_by_role("radio", name="Cash or tips").click()
    expect(page.get_by_text("a signed note from whoever pays you")).to_be_visible()
    page.get_by_role("button", name="Continue").click()
    page.get_by_label("In a usual month").fill("2140")
    page.get_by_role("button", name="Continue").click()
    page.get_by_role("checkbox", name="Working").click()
    page.get_by_role("button", name="Continue").click()
    page.get_by_role("button", name="Continue").click()     # current benefits: none
    page.get_by_role("button", name="Skip extras and see my programs").click()


def test_screener_to_programs(phone):
    answer_awa(phone)
    expect(phone.get_by_role("heading", name="Based on your answers, you may qualify for 8 programs.")).to_be_visible()
    expect(phone.get_by_text("$359–$590 / month")).to_be_visible()
    expect(phone.get_by_text("Start here")).to_be_visible()
    expect(phone.get_by_role("heading", name="At tax time")).to_be_visible()


def test_continue_waits_for_an_answer(phone):
    phone.goto(BASE + "/")
    phone.get_by_role("button", name="I'm ready").click()
    phone.get_by_role("button", name="Continue").click()
    expect(phone.get_by_role("button", name="Continue")).to_be_disabled()    # pay type not picked yet


def test_detail_apply_and_track(phone):
    answer_awa(phone)
    phone.get_by_label("See details for Child care help").click()
    expect(phone.get_by_text("Your child is under 13.").or_(phone.get_by_text("Your children are under 13."))).to_be_visible()
    expect(phone.get_by_text("You're working.")).to_be_visible()
    phone.get_by_role("link", name="Apply for child care help").click()
    expect(phone.get_by_text("You stay in control.")).to_be_visible()
    expect(phone.get_by_text("$2,140")).to_be_visible()
    phone.get_by_role("checkbox", name="Photo ID").click()
    expect(phone.get_by_text("1 of 5 ready")).to_be_visible()
    phone.get_by_role("button", name="I submitted it").click()
    expect(phone.get_by_role("heading", name="My applications")).to_be_visible()
    expect(phone.get_by_text("On waitlist")).to_be_visible()
    phone.get_by_role("button", name="Update Child care help").click()
    phone.get_by_label("Where it stands").select_option("approved")
    expect(phone.locator(".pill", has_text="Approved")).to_be_visible()


def test_letter_without_key_explains_plainly(phone):
    phone.goto(BASE + "/letter")
    phone.get_by_text("Or paste the words instead").click()
    phone.get_by_label("Letter text").fill("Your SNAP application was denied.")
    phone.get_by_role("button", name="Explain it").click()
    expect(phone.get_by_role("alert")).to_contain_text("isn't set up yet")


def test_delete_my_data(phone):
    answer_awa(phone)
    phone.goto(BASE + "/settings")
    phone.get_by_role("button", name="Delete my data").click()
    phone.get_by_role("button", name="Yes, delete everything").click()
    expect(phone.get_by_text("Done. Everything is deleted.")).to_be_visible()
    phone.goto(BASE + "/programs")
    expect(phone.get_by_role("heading", name="Let's see what you may qualify for")).to_be_visible()


def test_laptop_layout(server):
    with playwright.sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(BASE + "/help")
        expect(page.locator(".desk-tabs")).to_be_visible()
        expect(page.locator(".tabs")).to_be_hidden()
        browser.close()
