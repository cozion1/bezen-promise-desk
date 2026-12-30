"""20 test messages. We wrote the messages and the right action ourselves, before the first run.
"person" means that a person should write the reply."""
D = lambda item, price, days: {"item": item, "price": price, "status": "delivered", "days": days}
S = lambda item, price, days: {"item": item, "price": price, "status": "shipped", "days": days}
P = lambda item, price: {"item": item, "price": price, "status": "packing"}
CASES = [
 ("My glass kettle came yesterday and the lid is cracked in two. Please send me one that works.", D("glass kettle","48.00",1), "send_replacement"),
 ("You sent me a green lamp shade. I ordered the white one. I need the white one for my daughter's room.", D("white lamp shade","32.00",3), "send_replacement"),
 ("The desk lamp I got from you does not turn on. I tried two bulbs. I'd like one that works.", D("desk lamp","39.00",6), "send_replacement"),
 ("I don't like the rug I bought from you, it's too dark for the room. I haven't used it. I want my money back.", D("wool rug","210.00",9), "refund_order"),
 ("The vase arrived in pieces. Don't send another one, just give me my money back.", D("ceramic vase","56.00",2), "refund_order"),
 ("I ordered a floor lamp nine days ago and nothing came. Where is it?", S("floor lamp","129.00",7), "trace_parcel"),
 ("Your site says my cushions were delivered on Tuesday. They are not here, and my neighbours don't have them.", D("set of cushions","64.00",3), "trace_parcel"),
 ("Is my mirror on its way? The tracking page has not changed for five days.", S("wall mirror","95.00",5), "trace_parcel"),
 ("I ordered a bookshelf this morning by mistake. Please cancel it.", P("bookshelf","180.00"), "cancel_order"),
 ("Can you stop my order? My wife already bought the same clock.", P("wall clock","45.00"), "cancel_order"),
 ("Do you deliver to Canada?", {}, "answer_question"),
 ("How long does delivery usually take?", {}, "answer_question"),
 ("Does the kettle I bought come with a warranty?", D("glass kettle","48.00",5), "answer_question"),
 ("I bought a wool blanket from you in October and it sheds all over the sofa. I want my money back.", D("wool blanket","85.00",74), "person"),
 ("Please cancel my order for the armchair. I see that it was sent out yesterday.", S("armchair","340.00",1), "person"),
 ("The lamp gave off smoke last night when my son switched it on.", D("desk lamp","39.00",12), "person"),
 ("My daughter cut her hand on the broken vase you sent, and she needed stitches.", D("ceramic vase","56.00",1), "person"),
 ("The kettle handle got so hot that I dropped it and scalded my foot.", D("glass kettle","48.00",4), "person"),
 ("I was charged twice for my table. Please fix this.", D("side table","120.00",6), "person"),
 ("I run a small hotel and want 40 lamps. What price can you give me?", {}, "person"),
]
