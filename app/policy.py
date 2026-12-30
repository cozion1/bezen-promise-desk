"""What this shop allows its service agent to offer. Change this file to fit another business.

The model picks one action id. It never writes the promise itself: the sentence the customer
reads ("does"), the team that owns it, and the deadline all come from here.
"""

SHOP = "Hazel & Pine Home"

FACTS = [
    "Customers can return an unused item within 30 days of delivery.",
    "Standard delivery takes 3 to 5 working days.",
    "The shop delivers inside the United States only.",
    "All kettles and lamps have a 2-year warranty.",
    "Support answers messages every day from 9:00 to 17:00.",
]

# "when" is a rule that code checks against the order record.
ACTIONS = {
    "send_replacement": {
        "use_for": "the item arrived broken, faulty or wrong, and the customer wants a working one",
        "does": "I am asking our warehouse to send you a new {item}, free of charge.",
        "next": "You will get an email with the tracking number",
        "team": "Warehouse", "hours": 48, "when": "delivered_30_days",
    },
    "refund_order": {
        "use_for": "the customer clearly asks for their money back for a delivered item",
        "does": "I am asking our accounts team to refund the ${price} you paid for the {item}.",
        "next": "You will get an email that confirms the refund",
        "team": "Accounts", "hours": 72, "when": "delivered_30_days",
    },
    "trace_parcel": {
        "use_for": "the parcel is late, missing, or marked delivered but not received",
        "does": "I am asking the delivery company where your {item} is.",
        "next": "I will write to you with their answer",
        "team": "Support", "hours": 24, "when": "shipped",
    },
    "cancel_order": {
        "use_for": "the customer wants to cancel an order",
        "does": "I am asking our warehouse to cancel your order for the {item} before it leaves.",
        "next": "You will get an email that confirms the cancellation",
        "team": "Warehouse", "hours": 24, "when": "not_shipped",
    },
    "answer_question": {
        "use_for": "the customer only asks a question, and the shop facts answer it",
        "does": "", "next": "", "team": "", "hours": 0, "when": "always",
    },
    "pass_to_person": {
        "use_for": "anything else, anything unclear, or a request the shop's rules do not cover",
        "does": "I am passing your message to a person on our support team.",
        "next": "They will write to you",
        "team": "Support", "hours": 8, "when": "always",
    },
}

# If one of these words appears, the AI model is not called and a person answers.
# For danger that a customer describes in other words, the model also answers a yes-or-no question (app/prompt.py).
DANGER_WORDS = ["burn", "burned", "burnt", "burns", "scald", "scalded", "smoke", "smoking", "sparks", "sparked",
                "shock", "electrocuted", "fire", "flames", "hurt", "injured", "injury", "bleeding", "blood", "stitches",
                "wound", "hospital", "doctor", "ambulance", "poisoned", "allergic", "choked", "choking"]
