"""The guard is code, not a model. It decides what may be promised to a customer."""
import re
from datetime import datetime, timedelta

from .policy import ACTIONS, DANGER_WORDS, FACTS, SHOP

_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})

# Words that turn a kind sentence into a promise. The model may not use them; code writes the promise.
PROMISE_WORDS = re.compile(
    r"\b(refund\w*|replac\w*|compensat\w*|discount\w*|voucher\w*|credit|free|guarantee\w*|"
    r"we will|we'll|i will|i'll|will be|going to|right away|immediately|today|tomorrow|tonight|"
    r"within|as soon as|shortly|soon|i am sending|we are sending|i have sent|we have sent)\b", re.I)
NUMBER = re.compile(r"\d+(?:[.,]\d+)?")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.translate(_QUOTES)).strip().strip('"').strip().lower()


def danger(text: str) -> str | None:
    words = set(re.findall(r"[a-z]+", text.lower()))
    return next((w for w in DANGER_WORDS if w in words), None)


def rule_ok(rule: str, order: dict, now: datetime) -> tuple[bool, str]:
    """Check an action's rule against the order record."""
    status = order.get("status")
    if rule == "always":
        return True, "no condition"
    if not order:
        return False, "there is no order on record"
    if rule == "delivered_30_days":
        if status != "delivered" or not order.get("delivered_on"):
            return False, "the record does not show a delivery"
        days = (now - datetime.fromisoformat(order["delivered_on"])).days
        return days <= 30, f"delivered {days} days ago, the limit is 30"
    if rule == "shipped":
        return status in ("shipped", "delivered"), f"order status is '{status}'"
    if rule == "not_shipped":
        return status == "packing", f"order status is '{status}'"
    return False, f"unknown rule '{rule}'"


def check(reading: dict, text: str, order: dict, now: datetime) -> list[str]:
    """Return a list of problems. An empty list means the reading may be used."""
    problems = []
    quote = norm(str(reading.get("quote", "")))
    if len(quote.split()) < 2 or quote not in norm(text):
        problems.append("quote is not word for word from the customer's message")
    action = ACTIONS.get(reading.get("action"))
    if not action:
        problems.append(f"unknown action '{reading.get('action')}'")
    else:
        ok, why = rule_ok(action["when"], order, now)
        if not ok:
            problems.append(f"action '{reading['action']}' is not allowed: {why}")
    opening = str(reading.get("opening", ""))
    if not opening.strip():
        problems.append("opening is empty")
    if len(opening) > 300:
        problems.append("opening is longer than 300 characters")
    if reading.get("action") == "answer_question" and reading.get("fact") not in range(1, len(FACTS) + 1):
        problems.append("the answer does not point to a shop fact")
    known = set(NUMBER.findall(" ".join([text, *FACTS, *map(str, order.values())])))
    invented = [n for n in NUMBER.findall(opening) if n not in known]
    if invented:
        problems.append(f"number '{invented[0]}' is not in the record")
    return problems


def without_promises(opening: str) -> tuple[str, list[str]]:
    """Keep the kind sentences. Take out every sentence in which the model promises something."""
    kept, removed = [], []
    for sentence in re.split(r"(?<=[.!?])\s+", opening.strip()):
        (removed if PROMISE_WORDS.search(sentence) else kept).append(sentence)
    return " ".join(kept), removed


def due(action_id: str, now: datetime) -> datetime:
    """The deadline: a whole hour, inside the hours when the support team works (9:00 to 17:00)."""
    d = now + timedelta(hours=ACTIONS[action_id]["hours"])
    if d.minute or d.second:
        d = d.replace(minute=0, second=0) + timedelta(hours=1)
    if d.hour > 17:
        d = d.replace(hour=9) + timedelta(days=1)
    return d.replace(hour=max(d.hour, 9))


def say_when(d: datetime) -> str:
    return f"{d.strftime('%A')}, {d.day} {d.strftime('%B')} at {d.strftime('%H:%M')}"


def compose(reading: dict, customer: str, order: dict, now: datetime) -> str:
    """Write the reply. Every promise in it comes from policy.py, with a deadline."""
    parts = [f"Hello {customer.split()[0]},"]
    if reading["action"] == "answer_question":
        parts += [f"You asked us: \"{reading['quote'].strip()}\"", FACTS[reading["fact"] - 1]]
    else:
        a = ACTIONS[reading["action"]]
        opening, _ = without_promises(reading["opening"])
        parts.append(opening or f"Thank you for writing to us about your {order.get('item', 'order')}.")
        parts.append(f"{promise_line(reading['action'], order)} {a['next']} by {say_when(due(reading['action'], now))}.")
    return "\n\n".join([*parts, SHOP])


def promise_line(action_id: str, order: dict) -> str:
    return ACTIONS[action_id]["does"].format(item=order.get("item", "order"), price=order.get("price", ""))
