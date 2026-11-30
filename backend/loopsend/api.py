"""HTTP API. Stateless: all state is in Redis, all heavy work is on the queue.

Run with:  uvicorn loopsend.api:app --host 0.0.0.0 --port 8000
"""
from __future__ import annotations

import asyncio
import os
import time

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from redis import Redis
from rq import Queue

from . import __version__, guard, jobs
from .config import settings
from .models import JobView, ResolveRequest, Status
from .storage import LocalStorage, verify

TERMINAL = (Status.ready, Status.failed)


def client_ip(request: Request) -> str:
    if os.environ.get("TRUST_PROXY_HEADERS") == "1":           # behind Cloudflare / Fly proxy
        ip = request.headers.get("cf-connecting-ip") or request.headers.get("fly-client-ip")
        if ip:
            return ip
    return request.client.host if request.client else "unknown"


def create_app(redis: Redis | None = None, queue: Queue | None = None) -> FastAPI:
    r = redis or Redis.from_url(settings().redis_url)
    q = queue or Queue("convert", connection=r, default_timeout=settings().job_timeout_s)
    app = FastAPI(title="Loopsend API", version=__version__)
    app.add_middleware(CORSMiddleware, allow_origins=list(settings().cors_origins), allow_methods=["GET", "POST"],
                       allow_headers=["content-type"])

    def rate_limit(request: Request) -> None:
        window = int(time.time() // 3600)
        k = f"rl:{client_ip(request)}:{window}"
        n = r.incr(k)
        if n == 1:
            r.expire(k, 3600)
        if n > settings().rate_limit_per_hour:
            raise HTTPException(429, "hourly limit reached; please try again later")

    @app.get("/healthz")
    def healthz() -> dict:
        r.ping()
        return {"ok": True, "version": __version__}

    @app.post("/v1/resolve", status_code=202, response_model=JobView, dependencies=[Depends(rate_limit)])
    def resolve(body: ResolveRequest) -> JobView:
        url = str(body.url)
        try:
            guard.check(url)
        except guard.Blocked as e:
            raise HTTPException(400, str(e)) from e
        jid = jobs.job_id(url, body.profile)
        if jobs.claim(r, jid, source=url):
            q.enqueue("loopsend.worker.process", jid, url, body.profile.value, job_id=f"rq-{jid}-{int(time.time())}")
            return jobs.load(r, jid)
        view = jobs.load(r, jid)
        return view.model_copy(update={"cached": view.status is Status.ready})

    @app.get("/v1/jobs/{jid}", response_model=JobView)
    def get_job(jid: str) -> JobView:
        view = jobs.load(r, jid)
        if not view:
            raise HTTPException(404, "job not found or expired")
        return view

    @app.get("/v1/jobs/{jid}/events")
    async def events(jid: str) -> StreamingResponse:
        """Server-Sent Events: one message per status change, closed when the job finishes."""
        async def stream():
            last = None
            for _ in range(240):                                  # up to 2 minutes
                view = jobs.load(r, jid)
                if view is None:
                    yield 'event: error\ndata: {"error":"job not found"}\n\n'
                    return
                if view.status != last:
                    last = view.status
                    yield f"data: {jobs.dumps(view)}\n\n"
                if view.status in TERMINAL:
                    return
                await asyncio.sleep(0.5)
        return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})

    @app.get("/f/{name}")
    def file(name: str, e: int, s: str) -> FileResponse:
        if not verify(name, e, s):
            raise HTTPException(403, "this link has expired")
        try:
            path = LocalStorage().path(name)
        except ValueError as err:
            raise HTTPException(400, "bad file name") from err
        if not path.exists():
            raise HTTPException(404, "file expired")
        return FileResponse(path, filename=f"loopsend-{name}", headers={"Cache-Control": "private, max-age=3600"})

    return app


app = create_app() if os.environ.get("LOOPSEND_NO_APP") != "1" else None
