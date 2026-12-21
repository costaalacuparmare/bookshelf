import pytest
from pydantic import ValidationError

from bookshelf import services
from bookshelf.models import BookCreate


@pytest.mark.parametrize(
    "isbn,expected",
    [
        pytest.param("9780132350884", True, id="valid-13-digit"),
        pytest.param("0132350882", True, id="valid-10-digit"),
        pytest.param("978-0-13-235088-4", True, id="valid-13-hyphenated"),
        pytest.param("978 0 13 235088 4", True, id="valid-13-spaces"),
        pytest.param("123", False, id="too-short"),
        pytest.param("97801323508841", False, id="too-long"),
        pytest.param("", False, id="empty"),
        pytest.param("978013235088X", False, id="non-numeric"),
        pytest.param("0000000000000", True, id="all-zeros-length-only"),
    ],
)
def test_validate_isbn(isbn: str, expected: bool):
    assert services.validate_isbn(isbn) == expected


@pytest.mark.parametrize(
    "year,should_raise",
    [
        pytest.param(1970, False, id="past"),
        pytest.param(2020, False, id="recent"),
        pytest.param(1800, False, id="very-old"),
        pytest.param(2099, True, id="near-future"),
        pytest.param(3000, True, id="far-future"),
    ],
)
def test_year_validation(year: int, should_raise: bool):
    kwargs = {"title": "X", "author": "Y", "isbn": "9780135957059", "year": year}
    if should_raise:
        with pytest.raises(ValidationError):
            BookCreate(**kwargs)
    else:
        assert BookCreate(**kwargs).year == year


@pytest.mark.xfail(reason="ISBN check digit is not validated yet")
def test_validate_isbn_checksum():
    assert services.validate_isbn("9780132350885") is False
