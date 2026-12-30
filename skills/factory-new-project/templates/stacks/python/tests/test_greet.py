import pytest

from {{package}} import greet


def test_greet_returns_greeting() -> None:
    assert greet("Ada") == "Hello, Ada!"


def test_greet_rejects_blank_name() -> None:
    with pytest.raises(ValueError, match="empty"):
        greet("  ")
