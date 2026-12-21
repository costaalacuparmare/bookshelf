import sqlite3

from bookshelf.models import BookResponse


def calculate_average_rating(ratings: list[int]) -> float | None:
    if not ratings:
        return None
    return sum(ratings) / len(ratings)


def search_books(conn: sqlite3.Connection, query: str) -> list[BookResponse]:
    rows = conn.execute(
        "SELECT * FROM books WHERE title LIKE ? OR author LIKE ?",
        (f"%{query}%", f"%{query}%"),
    ).fetchall()
    return [BookResponse(**dict(row)) for row in rows]


def get_top_books(conn: sqlite3.Connection, n: int) -> list[BookResponse]:
    if n <= 0:
        return []
    rows = conn.execute(
        """
        SELECT b.id, b.title, b.author, b.isbn, b.year
        FROM books b
        LEFT JOIN reviews r ON b.id = r.book_id
        GROUP BY b.id
        ORDER BY COALESCE(AVG(r.rating), 0) DESC
        LIMIT ?
        """,
        (n,),
    ).fetchall()
    return [BookResponse(**dict(row)) for row in rows]


def validate_isbn(isbn: str) -> bool:
    digits = isbn.replace("-", "").replace(" ", "")
    return digits.isdigit() and len(digits) in (10, 13)
