import pytest

from pulsantiera import lingua


@pytest.fixture(autouse=True)
def in_italiano(monkeypatch):
    """Le prove leggono i testi italiani, qualunque sia la lingua del computer."""
    monkeypatch.setattr(lingua, "del_computer", lambda: "it")
    monkeypatch.setattr(lingua, "attuale", "it")
