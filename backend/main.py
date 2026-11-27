import os
import time
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pymysql
from pymysql.cursors import DictCursor

app = FastAPI(title="Notes API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class NoteCreate(BaseModel):
    title: str
    content: str


def get_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "db"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "app_user"),
        password=os.getenv("DB_PASSWORD", "app_password"),
        database=os.getenv("DB_NAME", "app_db"),
        cursorclass=DictCursor,
        autocommit=True,
    )


def init_db():
    for _ in range(15):
        try:
            conn = get_connection()
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS notes (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        title VARCHAR(255) NOT NULL,
                        content TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
            conn.close()
            return
        except Exception:
            time.sleep(2)
    raise RuntimeError("Could not initialize MySQL database.")


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/notes")
def list_notes():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, title, content, created_at FROM notes ORDER BY id DESC")
            return cur.fetchall()
    finally:
        conn.close()


@app.post("/api/notes", status_code=201)
def create_note(note: NoteCreate):
    if not note.title.strip() or not note.content.strip():
        raise HTTPException(status_code=400, detail="Title and content are required.")
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO notes (title, content) VALUES (%s, %s)",
                (note.title.strip(), note.content.strip()),
            )
            note_id = cur.lastrowid
            cur.execute("SELECT id, title, content, created_at FROM notes WHERE id = %s", (note_id,))
            return cur.fetchone()
    finally:
        conn.close()
