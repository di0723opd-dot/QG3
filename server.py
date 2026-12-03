import asyncio, os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
import core

@asynccontextmanager
async def life(app):
    core.init(); t = asyncio.create_task(core.run()); yield; t.cancel()
app = FastAPI(lifespan=life)
class Ctl(BaseModel):
    paused: bool | None = None; speed: float | None = None; interval: float | None = None

@app.get("/")
def index(): return FileResponse(os.path.join(os.path.dirname(__file__), "static", "index.html"))
@app.get("/api/rev")
def rev(): return {"rev": core.get("rev")}
@app.get("/api/feed")
def feed(): return core.feed()
@app.post("/api/control")
def control(c: Ctl):
    if c.paused is not None: core.put("paused", int(c.paused))
    if c.speed: core.put("speed", c.speed)
    if c.interval: core.put("interval", c.interval)
    core.bump(); return {"ok": True}

class Vote(BaseModel):
    kind: str; id: int; v: int
@app.post("/api/vote")
def vote(b: Vote):
    if b.kind in ("p", "c") and b.v in (-1, 0, 1):
        if b.v: core.vote(b.kind, b.id, "user", b.v)
        else: core.ex("DELETE FROM votes WHERE kind=? AND tid=? AND voter='user'", (b.kind, b.id))
        core.bump()
    return {"ok": True}
