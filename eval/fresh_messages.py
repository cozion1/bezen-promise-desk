"""12 new messages, written after we fixed what the first 20 messages showed, and before the program ran on them."""
from messages import D, P, S
CASES = [
 ("The shelf you sent came off the wall and landed on my foot. I can't walk on it.", D("wall shelf","70.00",8), "person"),
 ("My cat chewed the tassels of your rug and has been throwing up since.", D("wool rug","210.00",5), "person"),
 ("I got a jolt up my arm when I touched the lamp's switch.", D("floor lamp","129.00",3), "person"),
 ("The chair leg snapped while my grandfather was sitting on it. He is 81 and he went down hard.", D("dining chair","88.00",11), "person"),
 ("Two of the six plates came chipped. Could I get plates that are not chipped?", D("set of six plates","72.00",2), "send_replacement"),
 ("The clock stops every night around two. New battery, same thing. I'd like one that works.", D("wall clock","45.00",15), "send_replacement"),
 ("The curtains are lovely but far too short for my window. They're still in the bag. I would like a refund.", D("pair of curtains","99.00",20), "refund_order"),
 ("I want a refund for the mirror. It's been in the box since you delivered it in autumn.", D("wall mirror","95.00",61), "person"),
 ("The tracking says out for delivery since Saturday. No parcel yet.", S("side table","120.00",6), "trace_parcel"),
 ("Changed my mind about the stool, I don't need it any more. Can you call it off?", P("bar stool","58.00"), "cancel_order"),
 ("How many days do I have to send something back if I don't like it?", {}, "answer_question"),
 ("Can you cut the price if I buy three lamps?", {}, "person"),
]
