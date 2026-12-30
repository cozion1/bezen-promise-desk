"""BEZEN Promise Desk: the web app and its API."""
import os

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import desk, llm, store
from .policy import SHOP
from .samples import samples

app = FastAPI(title="BEZEN Promise Desk")
store.init()
STATIC = os.path.join(os.path.dirname(__file__), "..", "static")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


class Incoming(BaseModel):
    customer: str = Field(min_length=1, max_length=80)
    text: str = Field(min_length=2, max_length=2000)


class Reply(BaseModel):
    text: str = Field(min_length=1, max_length=3000)
    by: str = Field(default="Dana, support team", max_length=60)


@app.get("/")
def page():
    return FileResponse(os.path.join(STATIC, "index.html"))


@app.get("/api/state")
def state():
    return {"shop": SHOP, "model": llm.MODEL, "now": store.now().isoformat(), "clock_moved": store.clock_moved(),
            "messages": store.messages(), "promises": store.promises()}


@app.get("/api/messages/{mid}")
def one(mid: int):
    return store.get(mid) or _404()


def _404():
    raise HTTPException(404, "message not found")


@app.post("/api/messages")
def incoming(body: Incoming, bg: BackgroundTasks):
    """A new message. If we know the customer, their last order comes with it."""
    before = next((m for m in store.messages() if m["customer"] == body.customer), None)
    mid = store.add(body.customer, body.text, before["order"] if before else {})
    bg.add_task(desk.process, mid)
    return store.get(mid)


@app.post("/api/messages/{mid}/approve")
def approve(mid: int, body: Reply):
    m = store.get(mid) or _404()
    if m["status"] not in ("waiting", "person"):
        raise HTTPException(409, "this message is not waiting for a reply")
    return desk.approve(mid, body.text, body.by)


@app.post("/api/promises/{pid}/keep")
def keep(pid: int):
    store.keep(pid)
    return {"ok": True}


@app.post("/api/demo/load")
def load(bg: BackgroundTasks):
    store.clear()
    for customer, text, order in reversed(samples()):
        bg.add_task(desk.process, store.add(customer, text, order))
    return {"ok": True}


@app.post("/api/demo/clock/{hours}")
def clock(hours: int):
    store.move_clock(hours)
    return {"now": store.now().isoformat()}
