import os
import sqlite3
from contextlib import asynccontextmanager, closing
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

DATA_DIR = Path(os.environ.get("DATA_DIR", Path(__file__).parent / "data"))


def connect():
    db = sqlite3.connect(DATA_DIR / "todo.sqlite3", timeout=10)
    db.row_factory = sqlite3.Row
    return db


@asynccontextmanager
async def lifespan(app):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with closing(connect()) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed INTEGER NOT NULL DEFAULT 0
            )
        """)
    yield


app = FastAPI(title="ToDo", lifespan=lifespan)


class TaskInput(BaseModel):
    title: str = Field(min_length=1)
    description: str | None = None
    completed: bool = False


class Task(TaskInput):
    id: int


def read_task(db, item_id):
    row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Задача не найдена")
    return dict(row)


@app.post("/items", response_model=Task, status_code=201)
def create_task(task: TaskInput):
    with closing(connect()) as db, db:
        cursor = db.execute(
            "INSERT INTO items (title, description, completed) VALUES (?, ?, ?)",
            (task.title, task.description, task.completed),
        )
        return read_task(db, cursor.lastrowid)


@app.get("/items", response_model=list[Task])
def list_tasks():
    with closing(connect()) as db:
        return [dict(row) for row in db.execute("SELECT * FROM items ORDER BY id")]


@app.get("/items/{item_id}", response_model=Task)
def get_task(item_id: int):
    with closing(connect()) as db:
        return read_task(db, item_id)


@app.put("/items/{item_id}", response_model=Task)
def replace_task(item_id: int, task: TaskInput):
    with closing(connect()) as db, db:
        db.execute(
            "UPDATE items SET title=?, description=?, completed=? WHERE id=?",
            (task.title, task.description, task.completed, item_id),
        )
        return read_task(db, item_id)


@app.delete("/items/{item_id}", status_code=204)
def delete_task(item_id: int):
    with closing(connect()) as db, db:
        if not db.execute("DELETE FROM items WHERE id=?", (item_id,)).rowcount:
            raise HTTPException(404, "Задача не найдена")
    return Response(status_code=204)
