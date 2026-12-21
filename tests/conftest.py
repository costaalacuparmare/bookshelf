import pytest

from bookshelf import database
from bookshelf.models import BookCreate


@pytest.fixture
def db_conn(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.init_db()
    conn = database.get_connection()
    try:
        yield conn
    finally:
        conn.close()


@pytest.fixture
def sample_book() -> BookCreate:
    return BookCreate(
        title="The Pragmatic Programmer",
        author="David Thomas",
        isbn="9780135957059",
        year=1999,
    )


@pytest.fixture
def sample_books(sample_book) -> list[BookCreate]:
    return [
        BookCreate(
            title="Clean Code",
            author="Robert Martin",
            isbn="9780132350884",
            year=2008,
        ),
        BookCreate(
            title="Design Patterns",
            author="Gang of Four",
            isbn="9780201633610",
            year=1994,
        ),
        sample_book,
        BookCreate(
            title="Refactoring",
            author="Martin Fowler",
            isbn="9780201485677",
            year=1999,
        ),
        BookCreate(
            title="Working Effectively with Legacy Code",
            author="Michael Feathers",
            isbn="9780131177055",
            year=2004,
        ),
    ]


@pytest.fixture
def populated_db(db_conn, sample_books):
    for book in sample_books:
        db_conn.execute(
            "INSERT INTO books (title, author, isbn, year) VALUES (?, ?, ?, ?)",
            (book.title, book.author, book.isbn, book.year),
        )
    db_conn.executemany(
        """
        INSERT INTO reviews (book_id, rating, text, reviewer)
        SELECT id, ?, ?, ? FROM books WHERE isbn = ?
        """,
        [
            (5, "Essential.", "alice", "9780132350884"),
            (4, "Very good.", "bob", "9780132350884"),
            (3, "Decent.", "alice", "9780201633610"),
            (5, "Classic.", "carol", "9780135957059"),
        ],
    )
    db_conn.commit()
    return db_conn
