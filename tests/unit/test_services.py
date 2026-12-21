import pytest
from fastapi.testclient import TestClient

from bookshelf import services
from bookshelf.main import app


def test_average_rating_no_reviews():
    assert services.calculate_average_rating([]) is None


def test_average_rating_single_review():
    assert services.calculate_average_rating([4]) == 4.0


def test_average_rating_multiple_reviews():
    assert services.calculate_average_rating([5, 3, 4]) == 4.0


def test_search_books_by_title(populated_db):
    results = services.search_books(populated_db, "Clean")
    assert len(results) == 1
    assert results[0].title == "Clean Code"


def test_search_books_by_author(populated_db):
    results = services.search_books(populated_db, "Robert")
    assert len(results) == 1
    assert results[0].author == "Robert Martin"


def test_search_books_partial_match(populated_db):
    results = services.search_books(populated_db, "Prag")
    assert len(results) == 1
    assert results[0].title == "The Pragmatic Programmer"


def test_search_books_no_results(populated_db):
    assert services.search_books(populated_db, "Kubernetes") == []


def test_search_books_case_insensitive(populated_db):
    results = services.search_books(populated_db, "clean")
    assert len(results) == 1
    assert results[0].title == "Clean Code"


def test_get_top_books_orders_by_average_and_limits_results(populated_db):
    results = services.get_top_books(populated_db, 2)
    assert [book.title for book in results] == [
        "The Pragmatic Programmer",
        "Clean Code",
    ]


def test_get_top_books_sorts_unreviewed_books_last(populated_db):
    results = services.get_top_books(populated_db, 5)
    titles = [book.title for book in results]
    assert titles[:3] == [
        "The Pragmatic Programmer",
        "Clean Code",
        "Design Patterns",
    ]
    assert set(titles[3:]) == {"Refactoring", "Working Effectively with Legacy Code"}


@pytest.mark.parametrize("limit", [0, -1])
def test_get_top_books_nonpositive_limit_returns_empty(populated_db, limit):
    assert services.get_top_books(populated_db, limit) == []


def test_get_top_books_limit_exceeds_total(populated_db):
    assert len(services.get_top_books(populated_db, 999)) == 5


def test_get_top_books_with_no_reviews(db_conn, sample_book):
    db_conn.execute(
        "INSERT INTO books (title, author, isbn, year) VALUES (?, ?, ?, ?)",
        (sample_book.title, sample_book.author, sample_book.isbn, sample_book.year),
    )
    results = services.get_top_books(db_conn, 1)
    assert [book.title for book in results] == [sample_book.title]


def test_top_books_endpoint_returns_ranked_books(populated_db):
    with TestClient(app) as client:
        response = client.get("/books/top", params={"n": 2})

        assert response.status_code == 200
        books = response.json()
        assert [book["title"] for book in books] == [
            "The Pragmatic Programmer",
            "Clean Code",
        ]
        assert client.get(f"/books/{books[0]['id']}").status_code == 200


@pytest.mark.parametrize("limit", [0, 51])
def test_top_books_endpoint_rejects_out_of_range_limit(db_conn, limit):
    with TestClient(app) as client:
        response = client.get("/books/top", params={"n": limit})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "n"]


@pytest.mark.slow
def test_search_books_large_dataset(db_conn):
    db_conn.executemany(
        "INSERT INTO books (title, author, isbn, year) VALUES (?, ?, ?, ?)",
        [(f"Book {i}", "Author", f"{i:013d}", 2000) for i in range(10_000)],
    )
    db_conn.commit()

    assert len(services.search_books(db_conn, "Book 99")) == 111
