"""Test kontrolny: sprawdza, czy infrastruktura testów działa."""


def test_infrastructure_uses_in_memory_db(app_ctx, session, book_cls):
    assert "memory" in str(session.get_bind().url)

    session.add(book_cls("Test", "Autor", 2000, "novel"))
    session.commit()

    assert book_cls.query.count() == 1
