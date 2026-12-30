import os
import tempfile
from datetime import datetime

os.environ["DESK_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")

import pytest  # noqa: E402

from app import desk, guard, llm, store  # noqa: E402

NOW = datetime(2026, 12, 30, 10, 0)
TEXT = "The kettle arrived with a cracked lid. Can you send me one that works?"
ORDER = {"item": "glass kettle", "price": "48.00", "status": "delivered", "delivered_on": "2026-12-28"}


def reading(**kw):
    return {"quote": "arrived with a cracked lid", "happened": "x", "action": "send_replacement", "fact": 0,
            "opening": "I am sorry your kettle arrived with a cracked lid.", **kw}


@pytest.fixture(autouse=True)
def clean():
    store.init()
    store.clear()


def order_now(**kw):
    return {**ORDER, "delivered_on": store.now().date().isoformat(), **kw}


def test_good_reading_passes():
    assert guard.check(reading(), TEXT, ORDER, NOW) == []


@pytest.mark.parametrize("change,problem", [
    ({"quote": "my kettle is broken"}, "word for word"),
    ({"action": "send_gift"}, "unknown action"),
    ({"action": "cancel_order"}, "not allowed"),
    ({"opening": "Sorry. It cost 60 dollars."}, "not in the record"),
    ({"action": "answer_question", "fact": 0}, "shop fact"),
])
def test_guard_rejects(change, problem):
    assert any(problem in p for p in guard.check(reading(**change), TEXT, ORDER, NOW))


def test_refund_after_30_days_is_not_allowed():
    old = {**ORDER, "delivered_on": "2026-10-17"}
    assert any("limit is 30" in p for p in guard.check(reading(action="refund_order"), TEXT, old, NOW))


def test_reply_carries_the_promise_and_its_deadline():
    out = guard.compose(reading(), "Maya Torres", ORDER, NOW)
    assert "send you a new glass kettle, free of charge" in out and "by Friday, 1 January at 10:00" in out


def test_model_promises_are_taken_out_of_the_reply():
    r = reading(opening="I am sorry your kettle arrived with a cracked lid. We will also give you a discount.")
    out = guard.compose(r, "Maya Torres", ORDER, NOW)
    assert "cracked lid" in out and "discount" not in out


def test_a_question_is_answered_with_the_shop_fact_only():
    r = reading(action="answer_question", fact=3, quote="do you deliver to Canada?", opening="Yes we do!")
    out = guard.compose(r, "Lena Fischer", {}, NOW)
    assert "inside the United States only" in out and "Yes we do" not in out


@pytest.mark.parametrize("hour,expected", [(10, 10), (3, 9), (20, 9)])
def test_deadlines_fall_in_working_hours(hour, expected):
    assert guard.due("trace_parcel", NOW.replace(hour=hour)).hour == expected


def test_danger_goes_to_a_person_and_the_model_is_not_called():
    mid = store.add("Tom", "The lamp gave off smoke.", ORDER)
    m = desk.process(mid, read=lambda *a: pytest.fail("model was called"))
    assert m["status"] == "person" and "smoke" in m["reason"] and not m["draft"]


def test_danger_in_other_words_goes_to_a_person():
    m = desk.process(store.add("Ana", "The shelf fell on my foot.", order_now()), read=lambda *a: reading(danger=True))
    assert m["status"] == "person" and not m["draft"] and store.promises() == []


def test_two_bad_readings_go_to_a_person():
    mid = store.add("Maya", TEXT, order_now())
    m = desk.process(mid, read=lambda *a: reading(quote="made up words"))
    assert m["status"] == "person" and sum(s["who"] == "Model" for s in m["steps"]) == 2


def test_model_failure_goes_to_a_person():
    def down(*a):
        raise llm.ModelError("down")
    assert desk.process(store.add("Maya", TEXT, order_now()), read=down)["status"] == "person"


def test_nothing_is_promised_until_a_person_approves():
    m = desk.process(store.add("Maya", TEXT, order_now()), read=lambda *a: reading())
    assert m["status"] == "waiting" and store.promises() == []
    desk.approve(m["id"], m["draft"], "Dana")
    p = store.promises()[0]
    assert p["state"] == "open" and p["team"] == "Warehouse"
    assert guard.say_when(datetime.fromisoformat(p["due_at"])) in m["draft"]


def test_late_promise_sends_the_customer_to_a_person():
    m = desk.process(store.add("Maya", TEXT, order_now()), read=lambda *a: reading())
    desk.approve(m["id"], m["draft"], "Dana")
    store.move_clock(72)
    again = desk.process(store.add("Maya", "Hi, still no kettle.", order_now()), read=lambda *a: pytest.fail("model was called"))
    assert again["status"] == "person" and "broke a promise" in again["reason"]


def test_kept_promise_does_not_block_the_customer():
    m = desk.process(store.add("Maya", TEXT, order_now()), read=lambda *a: reading())
    desk.approve(m["id"], m["draft"], "Dana")
    store.keep(store.promises()[0]["id"])
    store.move_clock(72)
    again = desk.process(store.add("Maya", TEXT, order_now()), read=lambda *a: reading())
    assert again["status"] == "waiting"
