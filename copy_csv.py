from pathlib import Path

import streamlit.components.v1 as components

_copy_csv = components.declare_component(
    "redtech_copy_csv",
    path=str(Path(__file__).parent / "components" / "clipboard"),
)


def copy_csv_button(text: str, disabled: bool = False, key: str = "copy-csv") -> None:
    _copy_csv(text=text, disabled=disabled, key=key, default=None)
