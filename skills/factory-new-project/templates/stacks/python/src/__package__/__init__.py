"""{{name}}: {{description}}"""

__all__ = ["greet"]


def greet(name: str) -> str:
    """Return a greeting for ``name``."""
    if not name.strip():
        raise ValueError("name must not be empty")
    return f"Hello, {name.strip()}!"
