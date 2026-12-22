from pathlib import Path

import streamlit.components.v1 as components
import streamlit as st

_guest_search = components.declare_component(
    "redtech_guest_search",
    path=str(Path(__file__).parent / "components" / "guest_search"),
)


def guest_search(
    placeholder: str = "Search name, department, or ID",
    key: str = "guest-search",
) -> str:
    initial_value = st.session_state.get(key, "")
    if not isinstance(initial_value, str):
        raise ValueError("Guest search state is invalid")
    value = _guest_search(
        placeholder=placeholder,
        value=initial_value,
        key=key,
        default="",
    )
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("Guest search returned an invalid value")
    return value
