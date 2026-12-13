from app import migrate


def test_migrations_are_repeatable(database, capsys):
    assert migrate.apply_migrations(database) == []
    migrate.main()
    assert "актуальна" in capsys.readouterr().out
