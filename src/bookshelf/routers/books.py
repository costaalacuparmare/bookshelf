import sqlite3

from fastapi import APIRouter, HTTPException, Query

from bookshelf import services
from bookshelf.database import get_connection
from bookshelf.models import BookCreate, BookResponse, BookUpdate

router = APIRouter(prefix="/books", tags=["books"])

_UPDATABLE_FIELDS = {"title", "author", "isbn", "year"}


@router.post("/", response_model=BookResponse, status_code=201)
def create_book(book: BookCreate) -> BookResponse:
    with get_connection() as conn:
        try:
            cursor = conn.execute(
                "INSERT INTO books (title, author, isbn, year) VALUES (?, ?, ?, ?)",
                (book.title, book.author, book.isbn, book.year),
            )
            conn.commit()
        except sqlite3.IntegrityError as exc:
            raise HTTPException(
                status_code=409, detail="A book with this ISBN already exists"
            ) from exc

        row = conn.execute(
            "SELECT * FROM books WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=500, detail="Book could not be loaded")
    return BookResponse(**dict(row))


@router.get("/search", response_model=list[BookResponse])
def search_books(
    q: str = Query(min_length=1, description="Search query for title or author"),
) -> list[BookResponse]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM books WHERE title LIKE ? OR author LIKE ?",
            (f"%{q}%", f"%{q}%"),
        ).fetchall()
    return [BookResponse(**dict(row)) for row in rows]


@router.get("/top", response_model=list[BookResponse])
def top_books(n: int = Query(default=5, ge=1, le=50)) -> list[BookResponse]:
    with get_connection() as conn:
        return services.get_top_books(conn, n)


@router.get("/", response_model=list[BookResponse])
def list_books(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[BookResponse]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM books LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
    return [BookResponse(**dict(row)) for row in rows]


@router.get("/{book_id}", response_model=BookResponse)
def get_book(book_id: int) -> BookResponse:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM books WHERE id = ?",
            (book_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return BookResponse(**dict(row))


@router.put("/{book_id}", response_model=BookResponse)
def update_book(book_id: int, updates: BookUpdate) -> BookResponse:
    fields = {
        key: value
        for key, value in updates.model_dump(exclude_none=True).items()
        if key in _UPDATABLE_FIELDS
    }
    if not fields:
        raise HTTPException(status_code=422, detail="No fields provided for update")

    set_clause = ", ".join(f"{key} = ?" for key in fields)
    values = list(fields.values()) + [book_id]

    with get_connection() as conn:
        cursor = conn.execute(
            f"UPDATE books SET {set_clause} WHERE id = ?",  # noqa: S608
            values,
        )
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Book not found")

        row = conn.execute(
            "SELECT * FROM books WHERE id = ?",
            (book_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=500, detail="Book could not be loaded")
    return BookResponse(**dict(row))


@router.delete("/{book_id}", status_code=204)
def delete_book(book_id: int) -> None:
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM books WHERE id = ?",
            (book_id,),
        )
        conn.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Book not found")
