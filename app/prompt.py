"""What the model is asked to do: read the message, quote it, and pick one allowed action."""
from .policy import ACTIONS, FACTS, SHOP

SCHEMA = {
    "type": "object",
    "properties": {
        "danger": {"type": "boolean"},
        "quote": {"type": "string"},
        "happened": {"type": "string"},
        "action": {"type": "string", "enum": list(ACTIONS)},
        "fact": {"type": "integer", "minimum": 0, "maximum": len(FACTS)},
        "opening": {"type": "string"},
    },
    "required": ["danger", "quote", "happened", "action", "fact", "opening"],
}


def system_prompt() -> str:
    actions = "\n".join(f"- {k}: {v['use_for']}" for k, v in ACTIONS.items())
    facts = "\n".join(f"{i}. {f}" for i, f in enumerate(FACTS, 1))
    return f"""You read messages that customers send to {SHOP}, an online shop.
You do not make promises. The shop's program adds the promise after you.

Actions (pick exactly one):
{actions}

Shop facts:
{facts}

Return JSON with these fields:
- "danger": true if a person or an animal was harmed or could be harmed by the item, in any words. Else false.
- "quote": the customer's exact words, copied word for word, that show what they need.
- "happened": one sentence that says what happened to this customer. Name the item.
- "action": one action id from the list. A general question needs no order record.
- "fact": the number of the shop fact that answers the question, or 0 if the action is not answer_question.
- "opening": one or two short sentences to the customer. Say what happened to them, in plain words, so they
  see that you read their message. Do not greet them. If something went wrong, say sorry once.
  Never say what the shop will do. Do not use the words refund, replacement, free, soon, today, tomorrow."""


def user_prompt(text: str, order: dict, note: str = "") -> str:
    rec = ", ".join(f"{k}: {v}" for k, v in order.items()) or "no order on record"
    out = f"Order record: {rec}\n\nThe customer writes:\n{text}"
    return out + (f"\n\nYour previous answer was rejected: {note}. Fix it." if note else "")
