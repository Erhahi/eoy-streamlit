from pathlib import Path

import streamlit.components.v1 as components

_badge_grid = components.declare_component(
    "redtech_print_badges",
    path=str(Path(__file__).parent / "components" / "badges"),
)


def print_badges(badges: list[dict[str, str]], key: str = "print-badges") -> None:
    _badge_grid(badges=badges, key=key, default=None)
