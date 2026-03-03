import aiosqlite
from datetime import datetime

DB_PATH = "tickets.db"

async def init_db():
    """Создаёт таблицу заявок если её ещё нет."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                type_name TEXT,
                description TEXT,
                responsible TEXT DEFAULT '—',
                status TEXT DEFAULT 'Новая',
                comment TEXT DEFAULT '—',
                audio_path TEXT,
                created_at TEXT NOT NULL,
                closed_at TEXT
            )
        """)
        await db.commit()

async def create_ticket(user_id: int, type_name: str, description: str, audio_path: str) -> dict:
    """Создаёт новую заявку и возвращает её как словарь."""
    now = datetime.now().strftime("%d.%m.%Y %H:%M")
    
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """
            INSERT INTO tickets (user_id, type_name, description, audio_path, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, type_name, description, audio_path, now),
        )
        await db.commit()
        ticket_id = cursor.lastrowid
        return {
            "id": ticket_id,
            "number": f"TG-{ticket_id:05d}",
            "type_name": type_name,
            "description": description,
            "responsible": "—",
            "status": "Новая",
            "comment": "—",
            "created_at": now,
            "closed_at": None,
        }
    
async def get_tickets(user_id: int, limit: int = 5, offset: int = 0) -> list[dict]:
    """Возвращает заявки пользователя с пагинацией."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            SELECT * FROM tickets
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            (user_id, limit, offset),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]

async def count_tickets(user_id: int) -> int:
    """Считает общее количество заявок пользователя."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT COUNT(*) FROM tickets WHERE user_id = ?",
            (user_id,),
        )
        row = await cursor.fetchone()
        return row[0]
    
async def get_open_tickets(user_id: int) -> list[dict]:
    """Возвращает только открытые заявки пользователя."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            SELECT * FROM tickets
            WHERE user_id = ? AND status = 'Новая'
            ORDER BY id DESC
            """,
            (user_id,),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    
async def close_ticket(ticket_id: int, comment: str) -> dict:
    """Закрывает заявку: меняет статус и добавляет комментарий."""
    now = datetime.now().strftime("%d.%m.%Y %H:%M")

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            UPDATE tickets
            SET status = 'Закрыто', comment = ?, closed_at = ?
            WHERE id = ?
            """,
            (comment, now, ticket_id),
        )
        await db.commit()

        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,))
        row = await cursor.fetchone()
        return dict(row)