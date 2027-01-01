"""Runs BriefBox on your own computer: python run.py, then open http://localhost:8000"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"

if (ROOT / ".env").exists():  # must happen before the app is loaded
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        name, equals, value = line.strip().partition("=")
        if equals and value and not name.startswith("#"):
            os.environ.setdefault(name.strip(), value.strip())

import uvicorn  # noqa: E402
from starlette.responses import FileResponse  # noqa: E402
from starlette.routing import Mount, Route  # noqa: E402
from starlette.staticfiles import StaticFiles  # noqa: E402

from backend_rakesh.app import app  # noqa: E402


async def page(request):
    return FileResponse(DIST / "index.html")


if __name__ == "__main__":
    if not (DIST / "index.html").exists():
        raise SystemExit("The screens are not built yet. Run: npm install, then npm run build")
    app.router.routes.append(Mount("/assets", StaticFiles(directory=DIST / "assets")))
    app.router.routes.append(Route("/{path:path}", page))
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PORT", 8000)))
