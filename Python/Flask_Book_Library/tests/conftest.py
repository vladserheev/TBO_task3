"""
Wspólna konfiguracja testów (pytest).

Problem: project/__init__.py ma na sztywno ustawioną bazę 'data.sqlite',
a Flask-SQLAlchemy 3.x tworzy silnik bazy już w SQLAlchemy(app).
Dlatego PRZED importem aplikacji podmieniamy init_app tak, aby testy
korzystały z bazy w pamięci (sqlite:///:memory:) i nie dotykały prawdziwych danych.
"""
import os
import sys

import flask_sqlalchemy
import pytest

# Katalog główny projektu na ścieżce importów (żeby działało "import project")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

_original_init_app = flask_sqlalchemy.SQLAlchemy.init_app


def _init_app_with_test_db(self, app):
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["TESTING"] = True
    _original_init_app(self, app)


flask_sqlalchemy.SQLAlchemy.init_app = _init_app_with_test_db

from project import app as flask_app, db  # noqa: E402
from project.books.models import Book  # noqa: E402


@pytest.fixture
def app_ctx():
    """Kontekst aplikacji + czysta baza dla każdego testu."""
    with flask_app.app_context():
        db.create_all()
        yield
        db.session.rollback()
        db.drop_all()


@pytest.fixture
def session(app_ctx):
    return db.session


@pytest.fixture
def book_cls():
    return Book
