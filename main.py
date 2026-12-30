from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from pathlib import Path
from contextlib import closing
import sqlite3

app = FastAPI()

BASE = Path(__file__).resolve().parent
DB = BASE / "tickets.db"

def connect():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

# Create ticket database
with closing(connect()) as conn:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            category TEXT,
            priority TEXT,
            status TEXT DEFAULT 'Open',
            notes TEXT DEFAULT '',
            assigned_to TEXT DEFAULT 'Tier 1'
        )
    """)
    conn.commit()

class Ticket(BaseModel):
    title: str
    description: str
    category: str
    priority: str

class TicketUpdate(BaseModel):
    status: str
    notes: str
    assigned_to: str

# Open dashboard
@app.get("/")
def home():
    return FileResponse(BASE / "index.html")

# View all tickets
@app.get("/tickets")
def get_tickets():
    with closing(connect()) as conn:
        rows = conn.execute(
            "SELECT * FROM tickets ORDER BY id DESC"
        ).fetchall()
        return [dict(row) for row in rows]

# Create a ticket
@app.post("/tickets")
def create_ticket(ticket: Ticket):
    with closing(connect()) as conn:
        cursor = conn.execute("""
            INSERT INTO tickets
            (title, description, category, priority)
            VALUES (?, ?, ?, ?)
        """, (
            ticket.title,
            ticket.description,
            ticket.category,
            ticket.priority
        ))
        conn.commit()
        return {"id": cursor.lastrowid,
                "message": "Ticket created"}

# Update a ticket
@app.put("/tickets/{ticket_id}")
def update_ticket(ticket_id: int, ticket: TicketUpdate):
    with closing(connect()) as conn:
        cursor = conn.execute("""
            UPDATE tickets
            SET status = ?, notes = ?, assigned_to = ?
            WHERE id = ?
        """, (
            ticket.status,
            ticket.notes,
            ticket.assigned_to,
            ticket_id
        ))
        if cursor.rowcount == 0:
            raise HTTPException(404, "Ticket not found")
        conn.commit()
        return {"message": "Ticket updated"}