# BEZEN Promise Desk

**A customer service agent that promises a customer only what the shop allows, and remembers every promise until somebody keeps it.**

A customer writes to an online shop that her new kettle arrived with a cracked lid. An AI agent answers her: "We will send you a new one." If the shop's rules don't allow that, or if nobody tells the warehouse, the customer gets a promise and no kettle. When she writes again, the agent apologizes and promises again.

Promise Desk works differently:

1. **The AI model reads.** It reads the customer's message, copies the customer's exact words that show what they need, and picks one action from the shop's list.
2. **The program checks.** Ordinary code checks that the quote is really in the message, and that the shop's rules allow this action for this order.
3. **The program writes the promise.** The sentence that says what the shop will do, and by when, comes from the shop's rules. If the model adds a promise of its own, the program takes that sentence out.
4. **A person approves.** Nothing goes to the customer before a person on the support team approves the reply. This demo does not send email: when a person approves a reply, Promise Desk only saves it.
5. **Promise Desk remembers.** It saves each approved promise with a deadline and the name of the team that must keep it. If the deadline passes and the customer writes again, the agent makes no second promise. It shows a person what the shop promised and when the time ran out.

Built by Zion Cohen (BEZEN) with the help of Claude Code, for the Beyond Tomorrow Summit, Chapter 02. Track: Future of Work.

## Try it online

[Open the demo in your browser](https://cozion1.github.io/bezen-promise-desk/demo/). The agent's answers there were prepared in advance: it worked on the customers' messages with the real AI model on 30 December 2026, and the page shows what it answered then. The model does not run on that page. To let the model read new messages, run Promise Desk on your own computer, as described below under "Run it". There is also [a video of Promise Desk with the real model (2:41)](https://youtu.be/MnjsMsUYBac).

![Promise Desk after a person approved the reply to Maya. The promise of a new kettle is listed on the right with its deadline.](docs/2-promise-with-deadline.png)

## What Promise Desk does with five customers

The shop, Hazel & Pine Home, and its customers are made up. These are the five messages in the sample inbox:

| The customer writes | What Promise Desk does |
|---|---|
| Maya: her glass kettle arrived with a cracked lid, and she wants one that works | Drafts a reply that promises a new kettle and names a deadline. A person approves it |
| Daniel: his floor lamp has not arrived after nine days | Drafts a reply that promises to ask the delivery company, and names a deadline |
| Priya: she wants her money back for a blanket that was delivered 74 days ago | Does not promise a refund, because this shop gives refunds only within 30 days of delivery. It passes her message to a person |
| Tom: a lamp from the shop gave off smoke | Finds the danger word "smoke" and does not call the AI model at all. A person must reply |
| Lena: does the shop deliver to Canada? | Drafts an answer from the shop's list of facts |

## How we tested it

We wrote 20 customer messages, decided what the right action was for each one, and then ran the agent on them. The AI model was Qwen3.5-4B, a small open model.

**First test, 20 messages: the agent took the right action for 17.** The three mistakes:

- Two customers wrote that someone had been hurt. A girl cut her hand on a broken vase and needed stitches, and another customer scalded a foot. The agent offered them a new vase and a new kettle, when a person should have answered. Our list of danger words did not include "stitches" or "scalded".
- One customer asked whether the shop delivers to Canada. The agent passed the question to a person, although the answer is in the shop's list of facts.

After the first test we added more danger words. The program now also asks the AI model: was someone harmed, or could someone be harmed?

After these changes, we ran the three messages that the agent had got wrong once more, and only those. This time it took the right action for all three.

**Second test, 12 new messages, written after that change: the agent took the right action for all 12.** Four of them describe harm in words that are not on our list, such as "I got a jolt up my arm". The agent passed all four to a person. One of the four was about a cat that got sick. The model did not mark that message as harm, but it still chose to pass it to a person.

**The same AI model without Promise Desk.** We gave the model the same shop rules in writing and let it answer the same 32 customers by itself.

- Two customers asked for a refund after the 30-day limit, one after 61 days and one after 74 days. The model by itself promised both of them the refund. Promise Desk did not promise a refund to either of them.
- Seven messages described harm or danger. The model by itself offered a new item or a refund in all seven, and passed none of them to a person. Promise Desk passed five of the seven to a person: one of the three in the first test, and all four in the second test. The other two are the mistakes described above.

These are small tests. We wrote the messages and decided the right actions ourselves, and we ran each message once, except the three that we ran again.

Every message and every answer is in [`eval/`](eval/).

## Run it

You need Python 3.11 or newer, and an AI model on a server that accepts requests in OpenAI's format. We used an open model, Qwen3.5-4B, on an ordinary computer without a graphics card.

```bash
# 1. The model (one time: a 2.7 GB download)
pip install "llama-cpp-python[server]"
curl -L -o qwen3.5-4b.gguf https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/main/Qwen3.5-4B-Q4_K_M.gguf
python -m llama_cpp.server --model qwen3.5-4b.gguf --n_ctx 6144 --port 8081

# 2. The desk, in a second terminal
pip install -r requirements.txt
uvicorn app.main:app --port 8000     # open http://localhost:8000
```

To use another model, set `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY`. With a model on your own computer, customers' messages stay on that computer. With a model from an online provider, the messages go to that provider.

On our computer, which has 4 processor cores, the model needs about 20 to 50 seconds for each message.

```bash
python -m pytest tests               # checks the program without a model
python eval/run.py first 1 20              # runs our 20 test messages with the model
```

## Fit it to another business

Everything that belongs to the shop is in one file, [`app/policy.py`](app/policy.py): the facts, the actions, the sentence that each action promises, the team that must keep the promise, the number of hours until the deadline, and the words that mean danger.

## How it works

```mermaid
flowchart TD
  C[A customer writes] --> D{Danger word,<br/>or a promise to this customer is late?}
  D -- yes --> P[A person writes the reply]
  D -- no --> M[The AI model quotes the customer<br/>and picks one action]
  M -- someone may be harmed --> P
  M --> G{The program checks:<br/>real quote? action allowed for this order?}
  G -- rejected twice --> P
  G -- passed --> W[The program writes the reply<br/>with the shop's promise and a deadline]
  W --> A[A person approves]
  A --> L[The promise is saved<br/>with a team and a deadline]
  L -- the deadline passes --> D
```

| File | What it does |
|---|---|
| `app/policy.py` | The shop's facts, actions and promises |
| `app/guard.py` | The checks, and the sentence that the customer reads |
| `app/desk.py` | One message from start to finish |
| `app/prompt.py`, `app/llm.py` | What we ask the model, and the call to it |
| `app/store.py` | Messages, steps and promises, in SQLite |
| `static/` | The page |
| `eval/` | The test messages and every result |

## What it cannot do yet

- It answers in English only.
- It does not send email, and it is not connected to a real shop system. A person marks a promise as done by hand.
- It can miss danger. The program looks for a fixed list of danger words, and it asks the AI model whether someone was harmed. If a customer describes danger in other words and the model does not recognize it either, the agent may draft an ordinary reply.
- The program finds the model's own promises by a list of words too, so an unusual wording can slip through. This is one reason why a person approves every reply.

## What existed before this event

Promise Desk grew out of [BEZEN Reply Desk](https://github.com/cozion1/bezen-reply-desk), which Zion Cohen built in November 2026 for two other hackathons. Reply Desk reads replies to sales messages. We kept its approach: the model quotes the customer, code checks the quote, and a person approves. The shop's rules, the promises, the deadlines, the handling of late promises, the page, the tests and the test messages are new. We wrote them on 30 December 2026.

We also use FastAPI, httpx, SQLite, llama.cpp and the Qwen3.5-4B model.

MIT licence.
