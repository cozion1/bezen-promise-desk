"""One message, start to finish: safety, broken promises, reading, guard, draft, a person's approval, a tracked promise."""
from datetime import datetime

from . import guard, llm, store
from .policy import ACTIONS
from .prompt import SCHEMA, system_prompt, user_prompt


def to_person(mid: int, reason: str, draft: str = "", reading: dict | None = None) -> dict:
    store.update(mid, status="person", reason=reason, draft=draft, **({"reading": reading} if reading else {}))
    store.log(mid, "Guard", f"A person must write this reply. Reason: {reason}")
    return store.get(mid)


def process(mid: int, read=llm.read) -> dict:
    m = store.get(mid)
    word = guard.danger(m["text"])
    if word:
        return to_person(mid, f"the customer wrote '{word}', so someone may be in danger")

    late = [p for p in store.promises(m["customer"]) if p["state"] == "late"]
    if late:
        p = late[0]
        due = guard.say_when(datetime.fromisoformat(p["due_at"]))
        return to_person(mid, f"we broke a promise to {m['customer']}. We wrote: \"{p['promise']}\" "
                              f"The {p['team']} team had until {due}, and nobody marked it as done")

    store.update(mid, status="reading")
    note, reading, problems = "", {}, []
    for attempt in (1, 2):
        try:
            reading = read(system_prompt(), user_prompt(m["text"], m["order"], note), SCHEMA)
        except llm.ModelError as e:
            store.log(mid, "Model", str(e))
            return to_person(mid, "the AI model did not answer")
        store.log(mid, "Model", f"Read the message and chose the action '{reading.get('action')}'.")
        if reading.get("danger"):
            store.log(mid, "Model", "Marked the message as possible danger to a person or an animal.")
            return to_person(mid, "the AI model thinks that someone was harmed or could be harmed")
        problems = guard.check(reading, m["text"], m["order"], store.now())
        if not problems:
            break
        note = "; ".join(problems)
        store.log(mid, "Guard", f"Rejected reading {attempt}: {note}.")
    if problems:
        return to_person(mid, f"the guard rejected the model's reading twice ({problems[0]})", reading=reading)

    store.log(mid, "Guard", "Passed: the quote is the customer's own words, and the shop's rules allow the action.")
    if reading["action"] != "answer_question":
        for sentence in guard.without_promises(reading["opening"])[1]:
            store.log(mid, "Guard", f"Took out a sentence in which the model made its own promise: \"{sentence}\"")
    now = store.now()
    reading["due_at"] = guard.due(reading["action"], now).isoformat()   # the deadline that the reply names
    store.update(mid, status="waiting", reading=reading, draft=guard.compose(reading, m["customer"], m["order"], now))
    return store.get(mid)


def approve(mid: int, text: str, by: str) -> dict:
    m = store.get(mid)
    action = (m["reading"] or {}).get("action") if m["status"] == "waiting" else None
    store.update(mid, status="sent", sent=text, sent_by=by)
    edited = " after editing it" if m["draft"] and text.strip() != m["draft"].strip() else ""
    store.log(mid, by, f"Approved the reply{edited}.")
    if action and ACTIONS[action]["hours"]:
        a = ACTIONS[action]
        due = datetime.fromisoformat(m["reading"]["due_at"])
        store.promise(mid, m["customer"], guard.promise_line(action, m["order"]), a["team"], due)
        store.log(mid, "Desk", f"Saved the promise. The {a['team']} team has until {guard.say_when(due)}.")
    return store.get(mid)
