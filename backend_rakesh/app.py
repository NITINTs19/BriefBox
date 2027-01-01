"""The web API. It only receives and returns data. The work happens in service.py."""
import json

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ai_nitin import ai

from . import service, store

app = FastAPI(title="BriefBox", docs_url="/api/docs", openapi_url="/api/openapi.json")
MAX_BODY = 40_000


@app.exception_handler(service.Problem)
async def problem(request: Request, error: service.Problem):
    return JSONResponse({"error": error.message}, status_code=error.code)


async def read_body(request: Request) -> dict:
    raw = await request.body()
    if len(raw) > MAX_BODY:
        raise service.Problem("This is too large.", 413)
    try:
        body = json.loads(raw or b"{}")
    except ValueError:
        raise service.Problem("The data could not be read.")
    if not isinstance(body, dict):
        raise service.Problem("The data could not be read.")
    return body


@app.get("/api/health")
async def health(request: Request):
    return {"ok": True, "ai": ai.available(), "permanent_storage": store.is_permanent()}


@app.post("/api/projects")
async def create(request: Request):
    return service.create(await read_body(request))


@app.get("/api/project/{key}")
async def read(request: Request, key: str):
    return JSONResponse(service.read(key), headers={"Cache-Control": "no-store"})


@app.post("/api/project/{key}")
async def act(request: Request, key: str):
    return JSONResponse(service.act(key, await read_body(request)), headers={"Cache-Control": "no-store"})
