"""The web API. It only receives and returns data. The work happens in service.py, accounts.py and market.py."""
import json
import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from starlette.concurrency import run_in_threadpool

from ai_nitin import ai

from . import accounts, market, samples, service, store

app = FastAPI(title="BriefBox", docs_url="/api/docs", openapi_url="/api/openapi.json")
MAX_BODY = 40_000
MAX_SOUND_BODY = 3_300_000  # a recording of about 75 seconds
COOKIE = "briefbox_session"


@app.exception_handler(service.Problem)
async def problem(request: Request, error: service.Problem):
    return JSONResponse({"error": error.message}, status_code=error.code)


async def read_body(request: Request, most: int = MAX_BODY) -> dict:
    # Other websites cannot send this type without the browser asking us first, so they cannot act for a signed-in person.
    if not request.headers.get("content-type", "").startswith("application/json"):
        raise service.Problem("The data could not be read.", 415)
    raw = await request.body()
    if len(raw) > most:
        raise service.Problem("This is too large.", 413)
    try:
        body = json.loads(raw or b"{}")
    except ValueError:
        raise service.Problem("The data could not be read.")
    if not isinstance(body, dict):
        raise service.Problem("The data could not be read.")
    return body


async def who(request: Request):
    return await run_in_threadpool(accounts.from_token, request.cookies.get(COOKIE, ""))


async def answer(work, *values):
    """Runs database and AI work outside the main loop, so one slow request does not block the others."""
    return JSONResponse(await run_in_threadpool(work, *values), headers={"Cache-Control": "no-store"})


async def signed_in(work, *values):
    """Runs a sign-in step and puts the session in a cookie that scripts on the page cannot read."""
    token = await run_in_threadpool(work, *values)
    user = await run_in_threadpool(accounts.from_token, token)
    response = JSONResponse({"user": accounts.me(user)})
    response.set_cookie(COOKIE, token, max_age=accounts.DAYS * 86400, httponly=True, samesite="lax", secure=bool(os.environ.get("VERCEL")), path="/")
    return response


@app.get("/api/health")
async def health(request: Request):
    return {"ok": True, "ai": ai.available(), "permanent_storage": store.is_permanent()}


# ---- accounts ----------------------------------------------------------------------------------

@app.get("/api/me")
async def me(request: Request):
    user = await who(request)
    return JSONResponse({"user": accounts.me(user) if user else None}, headers={"Cache-Control": "no-store"})


@app.post("/api/register")
async def register(request: Request):
    return await signed_in(accounts.register, await read_body(request))


@app.post("/api/login")
async def login(request: Request):
    return await signed_in(accounts.login, await read_body(request))


@app.post("/api/logout")
async def logout(request: Request):
    await read_body(request)
    await run_in_threadpool(accounts.end_session, request.cookies.get(COOKIE, ""))
    response = JSONResponse({"user": None})
    response.delete_cookie(COOKIE, path="/")
    return response


@app.post("/api/profile")
async def profile(request: Request):
    body = await read_body(request)
    return await answer(accounts.save_profile, accounts.need(await who(request)), body)


@app.post("/api/demo")
async def demo(request: Request):
    return await signed_in(samples.start, await read_body(request))


@app.post("/api/demo/switch")
async def demo_switch(request: Request):
    await read_body(request)
    return await signed_in(samples.switch, await who(request))


# ---- platform ----------------------------------------------------------------------------------

@app.get("/api/home")
async def home(request: Request):
    return await answer(market.home, await who(request))


@app.post("/api/post")
async def post(request: Request):
    body = await read_body(request)
    return await answer(market.post, await who(request), body)


@app.post("/api/join")
async def join(request: Request):
    body = await read_body(request)
    return await answer(market.join, await who(request), body)


@app.get("/api/people")
async def people(request: Request):
    return await answer(market.people, await who(request))


@app.get("/api/jobs")
async def jobs(request: Request):
    return await answer(market.jobs, await who(request))


@app.get("/api/jobs/{key}")
async def job(request: Request, key: str):
    return await answer(market.job, await who(request), key)


@app.post("/api/jobs/{key}")
async def propose(request: Request, key: str):
    body = await read_body(request)
    return await answer(market.propose, await who(request), key, body)


@app.get("/api/proposals/{key}")
async def proposals(request: Request, key: str):
    return await answer(market.proposals, await who(request), key)


@app.post("/api/listing/{key}")
async def listing(request: Request, key: str):
    body = await read_body(request)
    return await answer(market.set_listing, await who(request), key, body)


@app.post("/api/hire/{key}")
async def hire(request: Request, key: str):
    body = await read_body(request)
    return await answer(market.hire, await who(request), key, body)


@app.get("/api/chat/{key}")
async def chat(request: Request, key: str):
    after = request.query_params.get("after", "0")
    return await answer(market.chat, key, await who(request), int(after) if after.isdigit() and len(after) < 19 else 0)


@app.post("/api/chat/{key}")
async def say(request: Request, key: str):
    body = await read_body(request)
    return await answer(market.say, key, await who(request), body)


@app.post("/api/hear")
async def hear(request: Request):
    body = await read_body(request, MAX_SOUND_BODY)
    return await answer(market.hear, await who(request), body)


@app.get("/api/voice/{key}/{seq}")
async def voice(request: Request, key: str, seq: str):
    made = await run_in_threadpool(market.voice, key, await who(request), int(seq) if seq.isdigit() and len(seq) < 19 else 0)
    return Response(made, media_type="audio/wav", headers={"Cache-Control": "private, max-age=86400"})


# ---- one project, by private link or by account ---------------------------------------------------

@app.post("/api/projects")
async def create(request: Request):
    return await answer(service.create, await read_body(request))


@app.get("/api/project/{key}")
async def read(request: Request, key: str):
    return await answer(service.read, key, await who(request))


@app.post("/api/project/{key}")
async def act(request: Request, key: str):
    body = await read_body(request)
    return await answer(service.act, key, body, await who(request))
