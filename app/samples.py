"""Sample inbox. The shop, the customers and the orders are made up."""
from datetime import timedelta

from . import store


def samples() -> list[tuple[str, str, dict]]:
    d = lambda n: (store.now() - timedelta(days=n)).date().isoformat()
    return [
        ("Maya Torres",
         "Hi, I ordered a glass kettle from you last week. It arrived on Monday and the lid was cracked in two. "
         "It was meant for my mother's birthday on Sunday. Can you send me one that works?",
         {"order": "1041", "item": "glass kettle", "price": "48.00", "status": "delivered", "delivered_on": d(2)}),
        ("Daniel Reed",
         "I ordered a floor lamp nine days ago. Your site said 3 to 5 working days and nothing has arrived. Where is it?",
         {"order": "1029", "item": "floor lamp", "price": "129.00", "status": "shipped", "shipped_on": d(7)}),
        ("Priya Shah",
         "I bought a wool blanket from you in October and it has started to shed all over the sofa. I want my money back.",
         {"order": "0877", "item": "wool blanket", "price": "85.00", "status": "delivered", "delivered_on": d(74)}),
        ("Tom Becker",
         "The desk lamp I bought from you gave off smoke last night when my son switched it on. We pulled the plug.",
         {"order": "1033", "item": "desk lamp", "price": "39.00", "status": "delivered", "delivered_on": d(12)}),
        ("Lena Fischer",
         "Hello, before I order a set of plates: do you deliver to Canada?", {}),
    ]
