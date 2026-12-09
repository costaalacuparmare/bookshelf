def test_populated_db_has_five_books(populated_db):
    count = populated_db.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    assert count == 5


def test_populated_db_first_book_has_two_reviews(populated_db):
    ratings = populated_db.execute(
        "SELECT rating FROM reviews WHERE book_id = 1 ORDER BY id"
    ).fetchall()
    assert [row["rating"] for row in ratings] == [5, 4]
