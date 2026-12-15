"""
Rozszerzony zestaw testów jednostkowych dla klasy project.books.models.Book.

Dopuszczalne wartości wzięte z aplikacji:
  - book_type: '2days', '5days', '10days'   (project/books/forms.py)
  - status:    'available' (domyślny)        (project/books/models.py, loans/views.py)

Sekcje:
  1. Testy poprawnych danych
  2. Testy niepoprawnych danych
  3. Testy wstrzyknięcia SQL i JavaScript
  4. Testy ekstremalne
"""
from datetime import datetime

import pytest
from sqlalchemy.exc import IntegrityError

from project.books.models import Book

VALID_BOOK_TYPES = ["2days", "5days", "10days"]
NEXT_YEAR = datetime.now().year + 1

# Oczekiwane zachowanie przy niepoprawnych danych: konstruktor rzuca wyjątek
INVALID_DATA_ERRORS = (ValueError, TypeError)


def make_book(**overrides):
    """Tworzy książkę z poprawnymi danymi; pojedyncze pola można nadpisać."""
    data = {
        "name": "Lalka",
        "author": "Boleslaw Prus",
        "year_published": 1890,
        "book_type": "5days",
    }
    data.update(overrides)
    return Book(**data)


# =====================================================================
# 1. TESTY POPRAWNYCH DANYCH
# =====================================================================
class TestValidData:

    def test_create_book_sets_all_fields(self, app_ctx):
        book = make_book()

        assert book.name == "Lalka"
        assert book.author == "Boleslaw Prus"
        assert book.year_published == 1890
        assert book.book_type == "5days"

    def test_default_status_is_available(self, app_ctx):
        book = make_book()

        assert book.status == "available"

    def test_explicit_status(self, app_ctx):
        book = make_book(status="available")

        assert book.status == "available"

    @pytest.mark.parametrize("book_type", VALID_BOOK_TYPES)
    def test_all_valid_book_types(self, app_ctx, book_type):
        book = make_book(book_type=book_type)

        assert book.book_type == book_type

    @pytest.mark.parametrize(
        "name, author, year",
        [
            ("Pan Tadeusz", "Adam Mickiewicz", 1834),
            ("Quo Vadis", "Henryk Sienkiewicz", 1896),
            ("Solaris", "Stanislaw Lem", 1961),
            ("Wiedzmin", "Andrzej Sapkowski", 1990),
            ("Clean Code", "Robert C. Martin", 2008),
        ],
    )
    def test_various_valid_books(self, app_ctx, name, author, year):
        book = make_book(name=name, author=author, year_published=year)

        assert (book.name, book.author, book.year_published) == (name, author, year)

    def test_polish_characters_are_preserved(self, app_ctx):
        book = make_book(name="Zażółć gęślą jaźń", author="Bolesław Prus")

        assert book.name == "Zażółć gęślą jaźń"
        assert book.author == "Bolesław Prus"

    def test_save_and_read_from_database(self, app_ctx, session):
        session.add(make_book())
        session.commit()

        saved = Book.query.filter_by(name="Lalka").first()
        assert saved is not None
        assert saved.id is not None
        assert saved.author == "Boleslaw Prus"
        assert saved.year_published == 1890
        assert saved.book_type == "5days"
        assert saved.status == "available"

    def test_save_multiple_books(self, app_ctx, session):
        session.add_all([make_book(name=f"Book {i}") for i in range(5)])
        session.commit()

        assert Book.query.count() == 5

    def test_ids_are_unique(self, app_ctx, session):
        a, b = make_book(name="A"), make_book(name="B")
        session.add_all([a, b])
        session.commit()

        assert a.id != b.id

    def test_update_book(self, app_ctx, session):
        book = make_book()
        session.add(book)
        session.commit()

        book.author = "Aleksander Glowacki"
        session.commit()

        assert session.get(Book, book.id).author == "Aleksander Glowacki"

    def test_delete_book(self, app_ctx, session):
        book = make_book()
        session.add(book)
        session.commit()

        session.delete(book)
        session.commit()

        assert Book.query.count() == 0

    def test_repr_contains_data(self, app_ctx):
        text = repr(make_book())

        assert "Lalka" in text
        assert "Boleslaw Prus" in text
        assert "1890" in text
        assert "5days" in text
        assert "available" in text


# =====================================================================
# 2. TESTY NIEPOPRAWNYCH DANYCH
#    Oczekiwanie: obiekt NIE powinien zostać utworzony (ValueError/TypeError).
#    Klasa Book nie ma walidacji, więc część testów ma prawo się nie udać.
# =====================================================================
class TestInvalidData:

    # --- name (wymagane, napis, niepuste) ---------------------------------
    @pytest.mark.parametrize(
        "name",
        [None, "", "   ", "\t\n", 123, 12.5, True, ["Lalka"], {"name": "Lalka"}],
        ids=["none", "empty", "spaces", "whitespace", "int", "float", "bool", "list", "dict"],
    )
    def test_invalid_name(self, app_ctx, name):
        with pytest.raises(INVALID_DATA_ERRORS):
            make_book(name=name)

    # --- author (opcjonalny w formularzu, ale musi być napisem) -----------
    @pytest.mark.parametrize(
        "author",
        [123, 45.6, True, ["Prus"], {"author": "Prus"}],
        ids=["int", "float", "bool", "list", "dict"],
    )
    def test_invalid_author_type(self, app_ctx, author):
        with pytest.raises(INVALID_DATA_ERRORS):
            make_book(author=author)

    # --- year_published (wymagany, liczba całkowita, realny rok) ----------
    @pytest.mark.parametrize(
        "year",
        [None, "abc", "1990", "", 1990.5, True, [1990], -1, -1990, NEXT_YEAR, 9999],
        ids=["none", "text", "numeric-string", "empty", "float", "bool", "list",
             "minus-one", "negative", "next-year", "far-future"],
    )
    def test_invalid_year_published(self, app_ctx, year):
        with pytest.raises(INVALID_DATA_ERRORS):
            make_book(year_published=year)

    # --- book_type (tylko '2days', '5days', '10days') ---------------------
    @pytest.mark.parametrize(
        "book_type",
        [None, "", "3days", "1day", "2DAYS", " 2days", "novel", 2, ["2days"]],
        ids=["none", "empty", "3days", "1day", "uppercase", "leading-space",
             "unknown", "int", "list"],
    )
    def test_invalid_book_type(self, app_ctx, book_type):
        with pytest.raises(INVALID_DATA_ERRORS):
            make_book(book_type=book_type)

    # --- status (tylko znane wartości) ------------------------------------
    @pytest.mark.parametrize(
        "status",
        [None, "", "unknown", "AVAILABLE", 1, True],
        ids=["none", "empty", "unknown", "uppercase", "int", "bool"],
    )
    def test_invalid_status(self, app_ctx, status):
        with pytest.raises(INVALID_DATA_ERRORS):
            make_book(status=status)

    # --- brakujące argumenty ----------------------------------------------
    @pytest.mark.parametrize("missing", ["name", "author", "year_published", "book_type"])
    def test_missing_required_argument(self, app_ctx, missing):
        data = {"name": "Lalka", "author": "Prus", "year_published": 1890, "book_type": "5days"}
        del data[missing]
        with pytest.raises(TypeError):
            Book(**data)

    def test_no_arguments(self, app_ctx):
        with pytest.raises(TypeError):
            Book()

    def test_unknown_argument(self, app_ctx):
        with pytest.raises(TypeError):
            make_book(isbn="978-83-01-00000-0")

    # --- ograniczenia bazy danych -----------------------------------------
    def test_duplicate_name_rejected_by_database(self, app_ctx, session):
        session.add(make_book(name="Lalka"))
        session.commit()

        session.add(make_book(name="Lalka", author="Ktos inny"))
        with pytest.raises(IntegrityError):
            session.commit()

    def test_invalid_book_cannot_be_saved(self, app_ctx, session):
        """Nawet jeśli obiekt powstanie, nie powinien trafić do bazy."""
        try:
            book = make_book(name=None, year_published="abc", book_type="xxx")
        except INVALID_DATA_ERRORS:
            return  # poprawne zachowanie - obiekt odrzucony już w konstruktorze
        session.add(book)
        with pytest.raises(Exception):
            session.commit()


# =====================================================================
# 3. TESTY WSTRZYKNIĘCIA KODU SQL I JAVASCRIPT
#    a) model powinien odrzucać niebezpieczne napisy (ValueError),
#    b) baza danych nie może zostać naruszona (ORM + zapytania parametryzowane),
#    c) dane nie powinny zawierać aktywnego kodu HTML/JS.
# =====================================================================
SQL_INJECTION_PAYLOADS = [
    "'; DROP TABLE books; --",
    "' OR '1'='1",
    "' OR 1=1 --",
    "\" OR \"\"=\"",
    "admin'--",
    "1; DELETE FROM books",
    "' UNION SELECT id, name, author, year_published, book_type, status FROM books --",
    "'; UPDATE books SET status='loaned'; --",
    "Robert'); DROP TABLE books;--",
    "' AND SLEEP(5) --",
]

JS_INJECTION_PAYLOADS = [
    "<script>alert('XSS')</script>",
    "<SCRIPT SRC=http://evil.example/xss.js></SCRIPT>",
    "<img src=x onerror=alert(1)>",
    "<svg onload=alert(1)>",
    "<body onload=alert('XSS')>",
    "<iframe src=\"javascript:alert(1)\"></iframe>",
    "javascript:alert(document.cookie)",
    "<a href=\"javascript:alert(1)\">click</a>",
    "\"><script>alert(1)</script>",
    "<div style=\"background:url(javascript:alert(1))\">",
]

TEXT_FIELDS = ["name", "author"]


class TestInjection:

    # --- a) model odrzuca niebezpieczne dane ------------------------------
    @pytest.mark.parametrize("field", TEXT_FIELDS)
    @pytest.mark.parametrize("payload", SQL_INJECTION_PAYLOADS)
    def test_sql_injection_rejected_by_model(self, app_ctx, field, payload):
        with pytest.raises(ValueError):
            make_book(**{field: payload})

    @pytest.mark.parametrize("field", TEXT_FIELDS)
    @pytest.mark.parametrize("payload", JS_INJECTION_PAYLOADS)
    def test_js_injection_rejected_by_model(self, app_ctx, field, payload):
        with pytest.raises(ValueError):
            make_book(**{field: payload})

    @pytest.mark.parametrize("payload", SQL_INJECTION_PAYLOADS[:3] + JS_INJECTION_PAYLOADS[:3])
    def test_injection_in_book_type_rejected(self, app_ctx, payload):
        with pytest.raises(ValueError):
            make_book(book_type=payload)

    @pytest.mark.parametrize("payload", SQL_INJECTION_PAYLOADS[:3] + JS_INJECTION_PAYLOADS[:3])
    def test_injection_in_status_rejected(self, app_ctx, payload):
        with pytest.raises(ValueError):
            make_book(status=payload)

    # --- b) baza danych nie zostaje naruszona -----------------------------
    @pytest.mark.parametrize("payload", SQL_INJECTION_PAYLOADS)
    def test_sql_injection_does_not_damage_database(self, app_ctx, session, payload):
        """Jeśli napis jednak trafi do bazy, musi być zapisany dosłownie jako dane."""
        session.add(make_book(name="Bezpieczna ksiazka"))
        session.commit()

        try:
            book = make_book(name=payload)
        except (ValueError, TypeError):
            return  # model odrzucił dane - też poprawnie
        session.add(book)
        session.commit()

        # tabela nadal istnieje, żaden rekord nie został usunięty/zmieniony
        assert Book.query.count() == 2
        assert Book.query.filter_by(name="Bezpieczna ksiazka").one().status == "available"
        # napis zapisany 1:1, a nie wykonany jako SQL
        assert session.get(Book, book.id).name == payload

    @pytest.mark.parametrize("payload", ["' OR '1'='1", "' OR 1=1 --", "\" OR \"\"=\""])
    def test_sql_injection_in_query_returns_nothing(self, app_ctx, session, payload):
        """Wyszukiwanie po nazwie z payloadem nie może zwrócić wszystkich rekordów."""
        session.add_all([make_book(name="A"), make_book(name="B"), make_book(name="C")])
        session.commit()

        assert Book.query.filter_by(name=payload).all() == []

    # --- c) brak aktywnego kodu w danych wyjściowych ----------------------
    @pytest.mark.parametrize("payload", JS_INJECTION_PAYLOADS)
    def test_repr_does_not_contain_active_html(self, app_ctx, payload):
        try:
            book = make_book(name=payload)
        except (ValueError, TypeError):
            return
        text = repr(book).lower()
        for dangerous in ("<script", "onerror=", "onload=", "javascript:", "<iframe"):
            assert dangerous not in text


# =====================================================================
# 4. TESTY EKSTREMALNE
#    Limity z modelu: name/author String(64), book_type/status String(20).
#    a) wartości graniczne poprawne  -> obiekt powstaje i zapisuje się,
#    b) wartości poza zakresem      -> model powinien rzucić ValueError.
# =====================================================================
NAME_MAX = 64
CURRENT_YEAR = datetime.now().year


class TestExtreme:

    # --- a) poprawne wartości graniczne -----------------------------------
    @pytest.mark.parametrize("field", ["name", "author"])
    def test_text_exactly_max_length(self, app_ctx, session, field):
        value = "a" * NAME_MAX
        book = make_book(**{field: value})
        session.add(book)
        session.commit()

        assert getattr(session.get(Book, book.id), field) == value

    def test_name_single_character(self, app_ctx, session):
        session.add(make_book(name="X"))
        session.commit()

        assert Book.query.filter_by(name="X").count() == 1

    @pytest.mark.parametrize("year", [1, 1450, CURRENT_YEAR],
                             ids=["year-1", "gutenberg", "current-year"])
    def test_year_boundaries_valid(self, app_ctx, session, year):
        book = make_book(year_published=year)
        session.add(book)
        session.commit()

        assert session.get(Book, book.id).year_published == year

    @pytest.mark.parametrize(
        "name",
        ["📚📖📕" * 5, "战争与和平", "الحرب والسلام", "Война и мир", "Ünïcödé Ñame",
         "á̂̃"],
        ids=["emoji", "chinese", "arabic-rtl", "cyrillic", "diacritics", "combining-chars"],
    )
    def test_unicode_names_preserved(self, app_ctx, session, name):
        book = make_book(name=name)
        session.add(book)
        session.commit()

        assert session.get(Book, book.id).name == name

    def test_many_books(self, app_ctx, session):
        session.add_all([make_book(name=f"Book {i:05d}") for i in range(1000)])
        session.commit()

        assert Book.query.count() == 1000

    # --- b) wartości poza zakresem ----------------------------------------
    @pytest.mark.parametrize("field", ["name", "author"])
    @pytest.mark.parametrize("length", [NAME_MAX + 1, 1_000, 10_000, 1_000_000],
                             ids=["65", "1k", "10k", "1M"])
    def test_text_too_long(self, app_ctx, field, length):
        with pytest.raises(ValueError):
            make_book(**{field: "a" * length})

    @pytest.mark.parametrize("field", ["book_type", "status"])
    def test_short_fields_too_long(self, app_ctx, field):
        with pytest.raises(ValueError):
            make_book(**{field: "x" * 21})

    def test_too_long_name_not_stored_in_database(self, app_ctx, session):
        """Jeśli obiekt powstanie, baza nie powinna przechować więcej niż 64 znaki."""
        try:
            book = make_book(name="a" * (NAME_MAX + 1))
        except ValueError:
            return
        session.add(book)
        session.commit()

        assert len(session.get(Book, book.id).name) <= NAME_MAX

    @pytest.mark.parametrize(
        "year",
        [0, 2**31, 2**63 - 1, 2**63, -(2**63), 10**100, float("inf"), float("-inf"), float("nan")],
        ids=["zero", "int32-overflow", "int64-max", "int64-overflow", "int64-min",
             "googol", "inf", "-inf", "nan"],
    )
    def test_year_extreme_values(self, app_ctx, year):
        with pytest.raises((ValueError, TypeError, OverflowError)):
            make_book(year_published=year)

    @pytest.mark.parametrize(
        "name",
        ["\x00", "Lalka\x00DROP", "\x07\x08\x1b", "​​​", "﻿", "\r\n" * 10],
        ids=["null-byte", "embedded-null", "control-chars", "zero-width-spaces", "bom",
             "only-newlines"],
    )
    def test_invisible_or_control_characters(self, app_ctx, name):
        with pytest.raises(ValueError):
            make_book(name=name)
