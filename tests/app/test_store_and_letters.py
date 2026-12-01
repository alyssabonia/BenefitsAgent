import io

import pytest

from benefits import letters as L
from benefits import store as S


@pytest.fixture(autouse=True)
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setenv("BENEFITS_DB_PATH", str(tmp_path / "t.db"))


def test_answers_round_trip_and_delete():
    uid = S.new_user_id()
    assert S.valid_id(uid) and not S.valid_id("../etc")
    S.save_answers(uid, {"household_size": 3})
    S.update_application(uid, "snap", status="submitted")
    S.update_application(uid, "snap", note="Interview Tuesday")
    apps = S.load_applications(uid)
    assert apps[0]["status"] == "submitted" and apps[0]["note"] == "Interview Tuesday"
    other = S.new_user_id()
    S.save_answers(other, {"household_size": 1})
    S.delete_user(uid)
    assert S.load_answers(uid) is None and S.load_applications(uid) == []
    assert S.load_answers(other) == {"household_size": 1}      # only her data is removed


def test_ai_daily_limit():
    uid = S.new_user_id()
    assert all(S.use_ai(uid, "2026-12-01", limit=2) for _ in range(2))
    assert not S.use_ai(uid, "2026-12-01", limit=2)
    assert S.use_ai(uid, "2026-12-02", limit=2)


# ---------- letter explainer (Gemini is faked here) ----------

def fake(reply):
    calls = []

    def call(prompt, image=None):
        calls.append((prompt, image))
        return reply
    call.calls = calls
    return call


def test_denial_letter_explained_with_next_steps():
    call = fake({"program": "snap", "decision": "denied", "summary": "SNAP said no for now.",
                 "why": "They didn't get your pay stubs.", "deadline": "Appeal by Jan 5, 2027",
                 "next_steps": ["Ask for a fair hearing by Jan 5."], "status": "not_approved",
                 "extra": "ignored"})
    out = L.explain(text="Notice of denial ...", call=call)
    assert out["program_name"] == "SNAP" and out["status_text"] == "Not approved"
    assert out["next_steps"][-1] == L.CALL_211
    assert any("apply again" in s for s in out["next_steps"])
    assert "extra" not in out
    assert "LETTER TEXT" in call.calls[0][0]
    assert "Do not tell her whether she qualifies" in call.calls[0][0]


def test_unknown_fields_are_dropped():
    out = L.explain(text="x", call=fake({"program": "lottery", "decision": "yay", "summary": "Hi",
                                         "status": "rich", "next_steps": "not a list"}))
    assert out["program"] is None and out["decision"] == "other" and out["status"] is None
    assert out["next_steps"] == [L.CALL_211]


def test_problem_reply_becomes_plain_error():
    with pytest.raises(L.LetterError, match="blurry"):
        L.explain(text="x", call=fake({"problem": "The photo is too blurry"}))


def test_needs_photo_or_text():
    with pytest.raises(L.LetterError):
        L.explain(call=fake({}))


def test_photo_is_shrunk_and_sent_not_saved(tmp_path):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (3000, 2000), "white").save(buf, "PNG")
    call = fake({"summary": "ok", "decision": "approved"})
    L.explain(photo=buf.getvalue(), call=call)
    mime, b64 = call.calls[0][1]
    assert mime == "image/jpeg" and len(b64) < 400_000
    assert not any(tmp_path.iterdir()) or all(p.suffix == ".db" for p in tmp_path.iterdir())


def test_not_a_photo():
    with pytest.raises(L.LetterError, match="isn't a photo"):
        L.explain(photo=b"hello", call=fake({}))


def test_no_key_message(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(L, "_env", lambda name: None)
    with pytest.raises(L.LetterError, match="isn't set up"):
        L.gemini("hi")
