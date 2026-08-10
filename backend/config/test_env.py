from config.env import read_bool, read_list


def test_read_bool_returns_true_for_1(monkeypatch):
    monkeypatch.setenv("TEST_VAR", "1")
    assert read_bool("TEST_VAR", "0") is True


def test_read_bool_returns_false_for_0(monkeypatch):
    monkeypatch.setenv("TEST_VAR", "0")
    assert read_bool("TEST_VAR", "1") is False


def test_read_bool_uses_default_when_unset(monkeypatch):
    monkeypatch.delenv("TEST_VAR", raising=False)
    assert read_bool("TEST_VAR", "1") is True


def test_read_list_splits_and_strips(monkeypatch):
    monkeypatch.setenv("TEST_VAR", " a , b ,c")
    assert read_list("TEST_VAR", "") == ["a", "b", "c"]


def test_read_list_uses_default_when_unset(monkeypatch):
    monkeypatch.delenv("TEST_VAR", raising=False)
    assert read_list("TEST_VAR", "*") == ["*"]


def test_read_list_returns_empty_when_default_empty(monkeypatch):
    monkeypatch.delenv("TEST_VAR", raising=False)
    assert read_list("TEST_VAR", "") == []
