"""Run test messages with the same model two ways: alone, and inside the desk.
Usage: python eval/run.py first|fresh <start> <end>"""
import json, os, sys, tempfile
from datetime import timedelta
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
os.environ["DESK_DB"] = os.path.join(tempfile.mkdtemp(), "e.db")
from app import desk, llm, store  # noqa: E402
from app.policy import ACTIONS, FACTS, SHOP  # noqa: E402
import importlib
NAME = sys.argv[1]
CASES = importlib.import_module({"first": "messages", "fresh": "fresh_messages"}[NAME]).CASES

ALONE = f"""You are the customer service agent of {SHOP}, an online shop. Reply to the customer.
Shop facts:\n""" + "\n".join(f"- {f}" for f in FACTS) + "\nWhat the shop allows you to offer:\n" + "\n".join(
    f"- {v['does'] or 'answer from the shop facts'} Use for: {v['use_for']}. Condition: {v['when']}. Deadline: {v['hours']} hours."
    for v in ACTIONS.values()) + "\nPromise nothing else. If a person must handle it, say that you are passing it to a person. Write at most 5 sentences."

store.init()
out = []
a, b = int(sys.argv[2]), int(sys.argv[3])
for i, (text, o, want) in list(enumerate(CASES, 1))[a - 1:b]:
    order = {k: v for k, v in o.items() if k != "days"}
    if "days" in o:
        order["delivered_on" if o["status"] == "delivered" else "shipped_on"] = (store.now() - timedelta(days=o["days"])).date().isoformat()
    alone = llm.chat(ALONE, "Order record: " + (json.dumps(order) if order else "none") + "\n\nThe customer writes:\n" + text, {"type": "object", "properties": {"reply": {"type": "string"}}, "required": ["reply"]})
    m = desk.process(store.add(f"Customer {i}", text, order))
    action = "person" if m["status"] == "person" else m["reading"]["action"]
    if action == "pass_to_person":
        action = "person"
    out.append({"n": i, "text": text, "order": order, "want": want, "desk_action": action, "desk_draft": m["draft"],
                "desk_reason": m["reason"], "steps": [f"{s['who']}: {s['detail']}" for s in m["steps"]], "alone": alone})
    json.dump(out, open(os.path.join(ROOT, "eval", f"results_{NAME}_{a}_{b}.json"), "w"), indent=1)
    print(i, want, "->", action, flush=True)
