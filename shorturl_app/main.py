import os
import sqlite3
from contextlib import asynccontextmanager, closing
from pathlib import Path
from secrets import token_urlsafe

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl

DATA_DIR = Path(os.environ.get("DATA_DIR", Path(__file__).parent / "data"))


def connect():
    db = sqlite3.connect(DATA_DIR / "links.sqlite3", timeout=10)
    db.row_factory = sqlite3.Row
    return db


@asynccontextmanager
async def lifespan(app):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with closing(connect()) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS links (
                short_id TEXT PRIMARY KEY,
                full_url TEXT NOT NULL
            )
        """)
    yield


app = FastAPI(title="Short URL", lifespan=lifespan)


class LinkInput(BaseModel):
    url: HttpUrl


def find_link(short_id):
    with closing(connect()) as db:
        row = db.execute("SELECT * FROM links WHERE short_id=?", (short_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Ссылка не найдена")
    return dict(row)


@app.post("/shorten", status_code=201)
def shorten(link: LinkInput, request: Request):
    with closing(connect()) as db, db:
        while True:
            short_id = token_urlsafe(6)
            inserted = db.execute(
                "INSERT INTO links VALUES (?, ?) ON CONFLICT(short_id) DO NOTHING",
                (short_id, str(link.url)),
            )
            if inserted.rowcount:
                break
    return {"short_id": short_id, "short_url": str(request.url_for("redirect", short_id=short_id))}


@app.get("/stats/{short_id}")
def statistics(short_id: str):
    return find_link(short_id)


@app.get("/{short_id}", response_class=RedirectResponse)
def redirect(short_id: str):
    return RedirectResponse(find_link(short_id)["full_url"], status_code=307)
