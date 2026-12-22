"""
Redtech EOY Party — Check-In  (shared, no-account version)
----------------------------------------------------------
A Streamlit web app anyone can use from a link, no Claude account needed.
- Find a guest by searching their name, OR scan their QR code with the camera.
- Tap Check In on arrival, Check Out on departure — each stamped in Lagos time.
- Every action is saved to ONE Google Sheet you own, so several people at the
  door share the same live record, and you can download it as CSV anytime.

Setup is in README.md. If Google Sheet secrets aren't configured, the app still
runs using a local file (single device only) so you can test.
"""

from datetime import datetime
import base64
import hashlib
import re
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
import numpy as np
import cv2
from copy_csv import copy_csv_button
from guest_search import guest_search
from print_badges import print_badges
from qr_camera import qr_camera

LAGOS = ZoneInfo("Africa/Lagos")
COLS = ["id", "name", "department", "check_in", "check_out", "status"]

st.set_page_config(page_title="EOY Party Check-In", page_icon="✅", layout="centered")

st.markdown(
    """
    <style>
    :root {
        --redtech-red: #B11116;
        --redtech-ink: #252525;
        --redtech-muted: #666666;
        --redtech-border: #E2E7ED;
        --redtech-surface: #FFFFFF;
        --redtech-green: #16794A;
        --redtech-page: #F5F6F8;
        --redtech-card: #EDF1F5;
    }

    header[data-testid="stHeader"],
    [data-testid="stToolbar"],
    [data-testid="stDecoration"],
    #MainMenu,
    footer {
        visibility: hidden;
        height: 0;
    }

    .block-container {
        max-width: 920px;
        padding: 0.35rem 1rem 2rem;
    }

    .redtech-brand-line {
        position: sticky;
        top: 0;
        z-index: 999;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.75rem;
        margin: 0 -0.25rem 0.75rem;
        padding: 0.55rem 0.25rem;
        background: rgba(245, 246, 248, 0.97);
        color: var(--redtech-ink);
    }

    .redtech-brand-title {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        font-size: 1rem;
        font-weight: 750;
    }

    .redtech-brand-dot {
        width: 0.6rem;
        height: 0.6rem;
        flex: 0 0 auto;
        border-radius: 50%;
        background: var(--redtech-red);
    }

    .redtech-save-state {
        color: #78818B;
        font-size: 0.78rem;
        white-space: nowrap;
    }

    h1, h2, h3 {
        color: var(--redtech-ink);
        letter-spacing: -0.025em;
    }

    [data-testid="stMetric"] {
        min-height: 4.5rem;
        padding: 0.65rem 0.8rem;
        border: 0;
        border-radius: 14px;
        background: var(--redtech-card);
    }

    [data-testid="stMetricLabel"] {
        color: var(--redtech-muted);
        font-size: 0.78rem;
        text-transform: uppercase;
    }

    [data-testid="stMetricValue"] {
        color: var(--redtech-ink);
        font-size: 1.45rem;
        font-weight: 750;
    }

    [data-testid="stTabs"] [role="tab"] {
        min-height: 2.8rem;
        padding: 0.55rem 0.75rem;
        border-radius: 0;
        font-size: 0.95rem;
        font-weight: 550;
    }

    [data-testid="stTabs"] [role="tab"][aria-selected="true"] {
        color: var(--redtech-red);
    }

    [data-testid="stTabs"] [role="tab"][aria-selected="true"] p {
        font-weight: 700;
    }

    [data-testid="stTabs"] [data-baseweb="tab-highlight"] {
        background: var(--redtech-red);
    }

    [data-testid="stButton"] button,
    [data-testid="stDownloadButton"] button {
        width: 100%;
        min-height: 3.25rem;
        border-radius: 12px;
        font-size: 1rem;
        font-weight: 650;
    }

    [data-testid="stButton"] button[kind="primary"] {
        border-color: var(--redtech-green);
        background: var(--redtech-green);
        color: white;
    }

    [data-testid="stButton"] button:disabled {
        cursor: not-allowed;
        opacity: 0.45;
    }

    [class*="st-key-check-out-"] [data-testid="stButton"] button {
        border-color: var(--redtech-red);
        background: var(--redtech-red);
        color: white;
    }

    [class*="st-key-action-in-"] [data-testid="stButton"] button[kind="primary"] {
        border-color: var(--redtech-green);
        background: var(--redtech-green);
        color: white;
    }

    [class*="st-key-action-out-"] [data-testid="stButton"] button[kind="primary"] {
        border-color: var(--redtech-red);
        background: var(--redtech-red);
        color: white;
    }

    [data-testid="stTextInput"] input {
        min-height: 3rem;
        border-radius: 12px;
        font-size: 1rem;
    }

    [data-testid="stTextInput"] label,
    [data-testid="stCameraInput"] label {
        display: none;
    }

    [class*="st-key-guest-card-"] [data-testid="stButton"] button {
        min-height: 2.7rem;
        border: 0;
        background: transparent;
        color: var(--redtech-ink);
        text-align: left;
        justify-content: flex-start;
        font-size: 1rem;
    }

    [class*="st-key-guest-card-"] [data-testid="stButton"] button:hover {
        border: 0;
        background: transparent;
        color: var(--redtech-red);
    }

    [data-testid="stVerticalBlockBorderWrapper"] {
        border-color: var(--redtech-border);
        border-radius: 18px;
        background: var(--redtech-surface);
        box-shadow: 0 4px 16px rgba(50, 20, 20, 0.06);
    }

    .redtech-status {
        display: inline-flex;
        align-items: center;
        margin: 0.25rem 0 0.5rem;
        padding: 0.35rem 0.8rem;
        border-radius: 999px;
        font-size: 0.9rem;
        font-weight: 700;
    }

    .redtech-status-inside {
        background: #E7F5ED;
        color: #11643C;
    }

    .redtech-status-left {
        background: #EEEEF0;
        color: #55565A;
    }

    .redtech-status-not-arrived {
        background: #FCEAEC;
        color: #941016;
    }

    .redtech-status-rsvp {
        background: #EEEEF0;
        color: #55565A;
    }

    [data-testid="stDialog"] [role="dialog"] {
        border-radius: 20px;
    }

    @media (max-width: 640px) {
        .block-container {
            padding: 0.2rem 0.5rem 1.25rem;
        }

        [data-testid="stHorizontalBlock"] {
            flex-wrap: wrap;
            gap: 0.4rem;
        }

        .st-key-metrics [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
            min-width: 0 !important;
            flex: 1 1 calc(33.333% - 0.8rem) !important;
        }

        .st-key-metrics [data-testid="stMetric"] {
            min-height: 4rem;
            padding: 0.55rem 0.25rem;
        }

        .st-key-metrics [data-testid="stMetricLabel"] {
            font-size: 0.62rem;
            line-height: 1.1;
        }

        .st-key-metrics [data-testid="stMetricValue"] {
            font-size: 1.25rem;
        }

        [data-testid="stTabs"] [role="tab"] {
            padding: 0.5rem 0.35rem;
            font-size: 0.86rem;
        }

        .redtech-brand-line {
            gap: 0.25rem;
        }

        .redtech-save-state {
            font-size: 0.68rem;
        }

        [data-testid="stDialog"] {
            align-items: flex-end !important;
        }

        [data-testid="stDialog"] [role="dialog"] {
            width: 100vw !important;
            max-width: 100vw !important;
            margin: auto 0 0 !important;
            border-radius: 20px 20px 0 0 !important;
        }

        [data-testid="stDialog"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
            min-width: 0 !important;
            flex: 1 1 calc(50% - 0.5rem) !important;
        }

        .st-key-checkin-toprow [data-testid="stHorizontalBlock"] {
            flex-wrap: nowrap !important;
            align-items: center;
        }

        .st-key-checkin-toprow [data-testid="stColumn"]:first-child {
            min-width: 0 !important;
            flex: 1 1 auto !important;
        }

        .st-key-checkin-toprow [data-testid="stColumn"]:last-child {
            min-width: 64px !important;
            flex: 0 0 72px !important;
        }

        .st-key-log-actions [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
            min-width: 0 !important;
            flex: 1 1 calc(50% - 0.5rem) !important;
        }

    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Password gate
# ---------------------------------------------------------------------------
def gate() -> bool:
    pwd_needed = st.secrets.get("app_password", "")
    if not pwd_needed or st.session_state.get("ok"):
        return True
    st.title("🔒 Staff login")
    p = st.text_input("Password", type="password")
    if st.button("Enter", use_container_width=True):
        if p.strip().casefold() == pwd_needed.strip().casefold():
            st.session_state["ok"] = True
            st.rerun()
        else:
            st.error("Wrong password.")
    return False


# ---------------------------------------------------------------------------
# Storage: Google Sheet if configured, else a local CSV fallback
# ---------------------------------------------------------------------------
@st.cache_data
def registrants() -> pd.DataFrame:
    df = pd.read_csv("registrants.csv", dtype=str).fillna("")
    df["id"] = df["id"].str.strip()
    return df


SHEET_HEADER_ALIASES = {
    "id": {"id", "guest_id"},
    "name": {"name", "guest_name"},
    "department": {"department", "dept"},
    "check_in": {"check_in", "checkin", "check_in_time", "arrival", "arrival_time"},
    "check_out": {"check_out", "checkout", "check_out_time", "departure", "departure_time"},
    "status": {"status", "attendance_status"},
}


def sheet_header_indexes(headers) -> dict:
    indexes = {}
    for index, value in enumerate(headers):
        header = re.sub(r"[^a-z0-9]+", "_", str(value).strip().casefold()).strip("_")
        for column, aliases in SHEET_HEADER_ALIASES.items():
            if header in aliases:
                indexes.setdefault(column, index)
                break
    return indexes


@st.cache_resource
def get_ws():
    """Return a gspread worksheet, or None to use the local fallback."""
    if "gcp_service_account" not in st.secrets or "sheet_key" not in st.secrets:
        return None
    import gspread
    from google.oauth2.service_account import Credentials

    creds = Credentials.from_service_account_info(
        dict(st.secrets["gcp_service_account"]),
        scopes=["https://www.googleapis.com/auth/spreadsheets"],
    )
    gc = gspread.authorize(creds)
    sh = gc.open_by_key(st.secrets["sheet_key"])
    try:
        ws = sh.worksheet("attendance")
    except Exception:
        ws = sh.add_worksheet("attendance", rows=400, cols=len(COLS))
    # Seed an empty sheet, or add a missing header without replacing records.
    values = ws.get_all_values()
    if not values:
        rows = [COLS]
        for _, r in registrants().iterrows():
            rows.append([r["id"], r["name"], r.get("department", ""), "", "", "registered"])
        ws.update(values=rows, range_name="A1")
    else:
        header_indexes = sheet_header_indexes(values[0])
        is_header = "id" in header_indexes and (
            "name" in header_indexes or "status" in header_indexes
        )
        if not is_header:
            ws.insert_row(list(COLS), index=1)
    return ws


LOCAL = "attendance_local.csv"


def load_log(ws) -> pd.DataFrame:
    if ws is not None:
        values = ws.get_all_values()
        if values:
            header_indexes = sheet_header_indexes(values[0])
            is_header = "id" in header_indexes and (
                "name" in header_indexes or "status" in header_indexes
            )
            indexes = (
                [header_indexes.get(column, index) for index, column in enumerate(COLS)]
                if is_header
                else list(range(len(COLS)))
            )
            data_rows = values[1:] if is_header else values
            rows = [
                [row[index] if index < len(row) else "" for index in indexes]
                for row in data_rows
            ]
            df = pd.DataFrame(rows, columns=COLS)
        else:
            df = pd.DataFrame(columns=COLS)
    else:
        try:
            df = pd.read_csv(LOCAL, dtype=str)
        except FileNotFoundError:
            reg = registrants().copy()
            df = pd.DataFrame({
                "id": reg["id"], "name": reg["name"],
                "department": reg.get("department", ""),
                "check_in": "", "check_out": "", "status": "registered",
            })
            df.to_csv(LOCAL, index=False)
    for c in COLS:
        if c not in df.columns:
            df[c] = ""
    out = df[COLS].fillna("").astype(str)
    out = out.replace({"nan": "", "NaN": "", "None": ""})
    for column in COLS:
        out[column] = out[column].str.strip()
    out["status"] = out["status"].str.casefold()
    return out


def now_str() -> str:
    return datetime.now(LAGOS).strftime("%Y-%m-%d %H:%M:%S")


def write_row(ws, df: pd.DataFrame, pid: str, rec: dict) -> None:
    """Persist one guest's row to the sheet (or local file)."""
    if ws is not None:
        ids = ws.col_values(1)
        try:
            r = ids.index(str(pid)) + 1
        except ValueError:
            r = len(ids) + 1
        ws.update(
            values=[[rec["id"], rec["name"], rec["department"], rec["check_in"], rec["check_out"], rec["status"]]],
            range_name=f"A{r}:F{r}",
        )
    else:
        df.loc[df["id"] == pid, COLS] = [rec[c] for c in COLS]
        df.to_csv(LOCAL, index=False)


def apply_action(ws, df: pd.DataFrame, pid: str, action: str) -> str:
    reg = registrants()
    g = reg[reg["id"] == pid]
    name = g["name"].iloc[0] if len(g) else ""
    dept = g["department"].iloc[0] if (len(g) and "department" in g) else ""
    row = df[df["id"] == pid]
    cur = row.iloc[0].to_dict() if len(row) else {"check_in": "", "check_out": ""}
    rec = {"id": pid, "name": name, "department": dept,
           "check_in": cur.get("check_in", ""), "check_out": cur.get("check_out", ""), "status": ""}

    if action == "in":
        if cur.get("check_in"):
            return f"⚠️ {name} already checked in at {cur['check_in']}"
        rec["check_in"] = now_str(); rec["status"] = "inside"
        msg = f"✅ Checked in: {name}"
    elif action == "out":
        if not cur.get("check_in"):
            return f"⚠️ {name} hasn't checked in yet"
        if cur.get("check_out"):
            return f"⚠️ {name} already checked out at {cur['check_out']}"
        rec["check_out"] = now_str(); rec["status"] = "left"
        msg = f"👋 Checked out: {name}"
    elif action == "undo_out":
        rec["check_out"] = ""; rec["status"] = "inside"
        msg = f"↩️ Re-opened: {name} back inside"
    else:  # undo_in
        rec["check_in"] = ""; rec["check_out"] = ""; rec["status"] = "registered"
        msg = f"↩️ Cleared: {name}"

    if ws is not None:
        import gspread
        from google.auth.exceptions import GoogleAuthError
        from requests.exceptions import RequestException

        write_errors = (
            gspread.exceptions.GSpreadException,
            GoogleAuthError,
            RequestException,
            OSError,
            ValueError,
        )
    else:
        write_errors = (OSError, ValueError)

    try:
        write_row(ws, df, pid, rec)
    except write_errors as exc:
        destination = "Google Sheets" if ws is not None else "local storage"
        return f"❌ Could not save {name} to {destination}: {exc}"
    st.session_state.setdefault("overlay", {})[str(pid)] = {
        "check_in": rec["check_in"],
        "check_out": rec["check_out"],
        "status": rec["status"] or "registered",
    }
    return msg


def overlay_recent_actions(df: pd.DataFrame, reg: pd.DataFrame, overlay: dict) -> pd.DataFrame:
    for pid, state in list(overlay.items()):
        mask = df["id"].astype(str) == str(pid)
        if mask.any():
            current = df.loc[mask].iloc[0]
            matches_sheet = all(
                str(current[field]) == str(state.get(field, ""))
                for field in ("check_in", "check_out", "status")
            )
            if matches_sheet:
                overlay.pop(pid)
                continue
            for field in ("check_in", "check_out", "status"):
                df.loc[mask, field] = state.get(field, "")
            continue

        guest = reg[reg["id"].astype(str) == str(pid)]
        if guest.empty:
            overlay.pop(pid)
            continue
        guest = guest.iloc[0]
        row = {
            "id": str(pid),
            "name": str(guest["name"]),
            "department": str(guest.get("department", "")),
            "check_in": state.get("check_in", ""),
            "check_out": state.get("check_out", ""),
            "status": state.get("status", "registered"),
        }
        df = pd.concat([df, pd.DataFrame([row], columns=COLS)], ignore_index=True)
    return df


# ---------------------------------------------------------------------------
# QR decode from a camera photo
# ---------------------------------------------------------------------------
def decode(image_bytes: bytes) -> str:
    arr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return ""
    data, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
    return (data or "").strip()


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
def status_of(row: dict) -> str:
    if not row.get("check_in"):
        return "reg"
    return "left" if row.get("check_out") else "in"


def is_attending(guest: pd.Series) -> bool:
    value = str(guest.get("attending", "true")).strip().casefold()
    return value not in {"false", "no", "0"}


def format_time(value: str) -> str:
    if not value:
        return ""
    parsed = pd.to_datetime(value, errors="coerce")
    return parsed.strftime("%d %b %H:%M") if not pd.isna(parsed) else str(value)


def build_log_csv(view: pd.DataFrame) -> str:
    export = view[["id", "name", "department", "check_in", "check_out", "status"]].copy()
    for column in ("check_in", "check_out"):
        export[column] = export[column].map(format_time)
    return export.to_csv(index=False)


def clear_attendance_data(ws, reg: pd.DataFrame) -> None:
    records = [
        [guest["id"], guest["name"], guest.get("department", ""), "", "", "registered"]
        for _, guest in reg.iterrows()
    ]
    if ws is not None:
        ws.clear()
        ws.update(values=[COLS] + records, range_name="A1")
    else:
        pd.DataFrame(records, columns=COLS).to_csv(LOCAL, index=False)


@st.cache_data(show_spinner=False)
def qr_badge_image(pid: str) -> np.ndarray:
    image = cv2.QRCodeEncoder_create().encode(str(pid))
    if image.ndim == 2:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
    return cv2.resize(image, None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST)


@st.cache_data(show_spinner=False)
def qr_badge_png(pid: str) -> str:
    success, encoded = cv2.imencode(".png", qr_badge_image(pid))
    if not success:
        raise RuntimeError(f"Could not generate the QR badge for guest ID {pid}.")
    return base64.b64encode(encoded).decode("ascii")


def close_guest_panel() -> None:
    st.session_state.pop("selected_guest", None)
    st.session_state["qr_reset_token"] = int(st.session_state.get("qr_reset_token", 0)) + 1
    st.session_state.pop("last_qr_hash", None)


@st.dialog("Guest details", width="small")
def person_panel(ws, df, pid):
    reg = registrants()
    g = reg[reg["id"] == pid]
    if g.empty:
        st.error("Not on the guest list.")
        if st.button("Close", key=f"close-{pid}", use_container_width=True):
            close_guest_panel()
            st.rerun()
        return
    g = g.iloc[0]
    row = df[df["id"] == pid]
    cur = row.iloc[0].to_dict() if len(row) else {}
    s = status_of(cur)

    labels = {
        "reg": ("Not arrived", "not-arrived"),
        "in": ("Inside", "inside"),
        "left": ("Left", "left"),
    }
    label, style = labels[s]
    st.subheader(g["name"])
    details = [str(g.get("department", ""))]
    if not is_attending(g):
        details.append("RSVP: Not attending")
    st.caption(" · ".join(value for value in details if value))
    st.markdown(
        f'<span class="redtech-status redtech-status-{style}">{label}</span>',
        unsafe_allow_html=True,
    )

    if s == "in":
        st.caption(f"Checked in at {format_time(cur.get('check_in', ''))}")
    elif s == "left":
        st.caption(
            f"In {format_time(cur.get('check_in', ''))} · "
            f"out {format_time(cur.get('check_out', ''))}"
        )

    check_in_col, check_out_col = st.columns(2)
    with check_in_col:
        with st.container(key=f"action-in-{pid}"):
            if st.button(
                "✅ Check IN",
                key=f"in-{pid}",
                type="primary",
                use_container_width=True,
                disabled=s != "reg",
            ):
                st.session_state["flash"] = apply_action(ws, df, pid, "in")
                close_guest_panel()
                st.rerun()
    with check_out_col:
        with st.container(key=f"action-out-{pid}"):
            if st.button(
                "👋 Check OUT",
                key=f"out-{pid}",
                type="primary",
                use_container_width=True,
                disabled=s != "in",
            ):
                st.session_state["flash"] = apply_action(ws, df, pid, "out")
                close_guest_panel()
                st.rerun()

    if s in {"in", "left"}:
        undo_action = "undo_in" if s == "in" else "undo_out"
        undo_label = "↶ Undo check-in" if s == "in" else "↶ Undo check-out (put back inside)"
        if st.button(undo_label, key=f"undo-{pid}", use_container_width=True):
            st.session_state["flash"] = apply_action(ws, df, pid, undo_action)
            close_guest_panel()
            st.rerun()

    if st.button("Close", key=f"close-{pid}", use_container_width=True):
        close_guest_panel()
        st.rerun()


def guest_card(df: pd.DataFrame, guest: pd.Series) -> None:
    pid = guest["id"]
    row = df[df["id"] == pid]
    current = row.iloc[0].to_dict() if len(row) else {}
    state = status_of(current)
    labels = {"reg": ("Not arrived", "not-arrived"), "in": ("Inside", "inside"), "left": ("Left", "left")}
    label, style = labels[state]
    if state == "reg" and not is_attending(guest):
        label, style = "RSVP: No", "rsvp"

    with st.container(border=True, key=f"guest-card-{pid}"):
        name_col, status_col = st.columns([5, 1])
        with name_col:
            if st.button(guest["name"], key=f"select-{pid}", type="tertiary", use_container_width=True):
                st.session_state["selected_guest"] = pid
                st.rerun()
            st.caption(guest.get("department", ""))
        with status_col:
            st.markdown(
                f'<span class="redtech-status redtech-status-{style}">{label}</span>',
                unsafe_allow_html=True,
            )


def main():
    if not gate():
        return

    ws = get_ws()
    df = load_log(ws)
    reg = registrants()

    overlay = dict(st.session_state.get("overlay", {}))
    if overlay:
        df = overlay_recent_actions(df, reg, overlay)
        if overlay:
            st.session_state["overlay"] = overlay
        else:
            st.session_state.pop("overlay", None)

    if ws is None:
        st.warning("Running in local test mode (no Google Sheet connected) — data stays on this device only. See README.md to connect the shared Sheet.", icon="⚠️")

    if st.session_state.get("flash"):
        st.toast(st.session_state.pop("flash"))

    save_state = "Google Sheets connected" if ws is not None else "Saved on this device"
    st.markdown(
        f'<div class="redtech-brand-line"><span class="redtech-brand-title">'
        f'<span class="redtech-brand-dot"></span>Redtech EOY Party — Check-In</span>'
        f'<span class="redtech-save-state">● {save_state}</span></div>',
        unsafe_allow_html=True,
    )

    expected = sum(is_attending(guest) for _, guest in reg.iterrows())
    arrived = int((df["check_in"] != "").sum())
    inside = int((df["status"] == "inside").sum())
    with st.container(key="metrics"):
        c1, c2, c3 = st.columns(3)
        c1.metric("Expected", expected)
        c2.metric("Arrived", arrived)
        c3.metric("Inside now", inside)

    t_checkin, t_log, t_badges = st.tabs(["Check-in", "Log", "Badges"])

    with t_checkin:
        with st.container(key="checkin-toprow"):
            search_col, qr_col = st.columns([4, 1], gap="small")
            with search_col:
                q = guest_search(
                    placeholder="Search name, department, or ID",
                    key="guest-search",
                ).strip().lower()
            with qr_col:
                with st.container(key="qr-capture"):
                    photo = qr_camera(
                        key="qr-photo",
                        reset_token=int(st.session_state.get("qr_reset_token", 0)),
                    )

        st.caption("Type a name to find someone, or tap QR to scan their code. Tap a person to check them in or out.")

        selected = st.session_state.get("selected_guest")
        if selected is None and q:
            hits = reg[reg.apply(lambda r: q in f"{r['name']} {r.get('department','')} {r['id']}".lower(), axis=1)]
            if hits.empty:
                st.info("No match.")
            for _, guest in hits.head(12).iterrows():
                guest_card(df, guest)
        elif selected is None and photo is not None:
            photo_hash = hashlib.sha256(photo).hexdigest()
            if photo_hash != st.session_state.get("last_qr_hash"):
                st.session_state["last_qr_hash"] = photo_hash
                code = decode(photo)
                if not code:
                    st.warning("No QR detected — try again or use Search.")
                else:
                    match = reg[reg["id"] == code]
                    if match.empty:
                        suffix = re.search(r"(\d+)\s*$", code)
                        if suffix:
                            match = reg[reg["id"] == suffix.group(1)]
                    if match.empty:
                        st.error(f"QR '{code}' is not on the guest list.")
                    else:
                        st.session_state["selected_guest"] = match["id"].iloc[0]
                        st.rerun()
        elif selected is None and photo is None:
            st.session_state.pop("last_qr_hash", None)

        if selected is not None:
            person_panel(ws, df, selected)

    with t_log:
        f = st.radio("Show", ["All arrived", "Still inside", "Left"], horizontal=True, label_visibility="collapsed")
        view = df[df["check_in"] != ""].copy()
        if f == "Still inside":
            view = view[view["status"] == "inside"]
        elif f == "Left":
            view = view[view["status"] == "left"]
        view = view.sort_values("check_in", ascending=False)
        if view.empty:
            st.info("Nothing here yet.")
        else:
            table = view[["name", "check_in", "check_out"]].copy()
            table["check_in"] = table["check_in"].map(format_time)
            table["check_out"] = table["check_out"].map(format_time)
            table = table.rename(columns={"name": "Name", "check_in": "In", "check_out": "Out"})
            st.dataframe(table, use_container_width=True, hide_index=True)
        st.caption(f"{arrived} of {expected} expected have arrived · {inside} still inside.")
        csv_text = build_log_csv(view)
        with st.container(key="log-actions"):
            copy_col, download_col = st.columns(2)
            with copy_col:
                copy_csv_button(csv_text, disabled=view.empty, key="copy-log-csv")
            with download_col:
                st.download_button(
                    "⬇️ Download CSV",
                    data=csv_text.encode("utf-8"),
                    file_name="eoy-attendance.csv",
                    mime="text/csv",
                    use_container_width=True,
                    disabled=view.empty,
                )
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()

        with st.expander("Clear all check-in data"):
            st.caption("This resets every guest to Not arrived in the connected attendance store.")
            if not st.session_state.get("confirm_reset"):
                if st.button("Continue to reset", key="start-reset", use_container_width=True):
                    st.session_state["confirm_reset"] = True
                    st.rerun()
            else:
                confirmation_key = (
                    f"reset-confirmation-{st.session_state.get('reset-form-generation', 0)}"
                )
                confirmation = st.text_input(
                    "Type RESET to confirm",
                    key=confirmation_key,
                )
                confirm_col, cancel_col = st.columns(2)
                with confirm_col:
                    if st.button(
                        "Confirm clear",
                        key="confirm-reset",
                        use_container_width=True,
                        disabled=confirmation.strip().upper() != "RESET",
                    ):
                        clear_attendance_data(ws, reg)
                        st.session_state.pop("overlay", None)
                        st.session_state["confirm_reset"] = False
                        st.session_state["reset-form-generation"] = (
                            st.session_state.get("reset-form-generation", 0) + 1
                        )
                        st.session_state.pop("selected_guest", None)
                        st.session_state["flash"] = "All check-in data was cleared."
                        st.rerun()
                with cancel_col:
                    if st.button("Cancel", key="cancel-reset", use_container_width=True):
                        st.session_state["confirm_reset"] = False
                        st.session_state["reset-form-generation"] = (
                            st.session_state.get("reset-form-generation", 0) + 1
                        )
                        st.rerun()

    with t_badges:
        attending_guests = reg[reg.apply(is_attending, axis=1)]
        st.caption(f"QR badges for {len(attending_guests)} expected guests. Each code contains only the guest ID.")
        badges = [
            {
                "name": guest["name"],
                "department": guest.get("department", ""),
                "id": guest["id"],
                "qr": qr_badge_png(guest["id"]),
            }
            for _, guest in attending_guests.iterrows()
        ]
        print_badges(badges, key="guest-badges")


if __name__ == "__main__":
    main()
