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
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
import numpy as np
import cv2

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

    [class*="st-key-check-out-"] [data-testid="stButton"] button {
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

    [class*="st-key-qr-capture"] [data-testid="stCameraInput"] button {
        min-height: 3rem;
        padding: 0.5rem;
        border-color: var(--redtech-red);
        border-radius: 12px;
        background: var(--redtech-red);
        color: #FFFFFF;
        font-size: 0;
        font-weight: 700;
    }

    [class*="st-key-qr-capture"] [data-testid="stCameraInput"] button svg {
        display: none;
    }

    [class*="st-key-qr-capture"] [data-testid="stCameraInput"] button::after {
        content: "📷 QR";
        font-size: 0.9rem;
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

    @media (max-width: 640px) {
        .block-container {
            padding: 0.2rem 0.5rem 1.25rem;
        }

        [data-testid="stHorizontalBlock"] {
            flex-wrap: wrap;
            gap: 0.4rem;
        }

        .st-key-metrics [data-testid="stHorizontalBlock"] > [data-testid="column"] {
            min-width: 0 !important;
            flex: 1 1 calc(33.333% - 0.3rem) !important;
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
        if p == pwd_needed:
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
    # Seed header + one row per registrant on first use
    values = ws.get_all_values()
    if not values:
        rows = [COLS]
        for _, r in registrants().iterrows():
            rows.append([r["id"], r["name"], r.get("department", ""), "", "", "registered"])
        ws.update("A1", rows)
    return ws


LOCAL = "attendance_local.csv"


def load_log(ws) -> pd.DataFrame:
    if ws is not None:
        recs = ws.get_all_records()
        df = pd.DataFrame(recs) if recs else pd.DataFrame(columns=COLS)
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
    return out.replace({"nan": "", "NaN": "", "None": ""})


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
            f"A{r}:F{r}",
            [[rec["id"], rec["name"], rec["department"], rec["check_in"], rec["check_out"], rec["status"]]],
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

    write_row(ws, df, pid, rec)
    return msg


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


def person_panel(ws, df, pid):
    reg = registrants()
    g = reg[reg["id"] == pid]
    if g.empty:
        st.error("Not on the guest list."); return
    g = g.iloc[0]
    row = df[df["id"] == pid]
    cur = row.iloc[0].to_dict() if len(row) else {}
    s = status_of(cur)

    with st.container(border=True):
        st.subheader(g["name"])
        st.caption(g.get("department", ""))
        if s == "reg":
            st.markdown(
                '<span class="redtech-status redtech-status-not-arrived">Not arrived</span>',
                unsafe_allow_html=True,
            )
            with st.container(key=f"check-in-{pid}"):
                if st.button("✅ Check IN", key=f"in{pid}", type="primary", use_container_width=True):
                    st.session_state["flash"] = apply_action(ws, df, pid, "in"); st.rerun()
        elif s == "in":
            st.markdown(
                '<span class="redtech-status redtech-status-inside">Inside</span>',
                unsafe_allow_html=True,
            )
            st.caption(f"Checked in at {cur.get('check_in', '')}")
            with st.container(key=f"check-out-{pid}"):
                if st.button("👋 Check OUT", key=f"out{pid}", type="primary", use_container_width=True):
                    st.session_state["flash"] = apply_action(ws, df, pid, "out"); st.rerun()
            if st.button("Undo check-in", key=f"ui{pid}", use_container_width=True):
                st.session_state["flash"] = apply_action(ws, df, pid, "undo_in"); st.rerun()
        else:
            st.markdown(
                '<span class="redtech-status redtech-status-left">Left</span>',
                unsafe_allow_html=True,
            )
            st.caption(f"In {cur.get('check_in', '')} · out {cur.get('check_out', '')}")
            if st.button("Undo check-out (put back inside)", key=f"uo{pid}", use_container_width=True):
                st.session_state["flash"] = apply_action(ws, df, pid, "undo_out"); st.rerun()


def guest_card(df: pd.DataFrame, guest: pd.Series) -> None:
    pid = guest["id"]
    row = df[df["id"] == pid]
    current = row.iloc[0].to_dict() if len(row) else {}
    state = status_of(current)
    labels = {"reg": ("Not arrived", "not-arrived"), "in": ("Inside", "inside"), "left": ("Left", "left")}
    label, style = labels[state]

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

    if ws is None:
        st.warning("Running in local test mode (no Google Sheet connected) — data stays on this device only. See README.md to connect the shared Sheet.", icon="⚠️")

    if st.session_state.get("flash"):
        st.toast(st.session_state.pop("flash"))

    save_state = "Google Sheets connected" if ws is not None else "Saved on this device"
    st.markdown(
        f'<div class="redtech-brand-line"><span class="redtech-brand-title">'
        f'<span class="redtech-brand-dot"></span>EOY Party Check-In</span>'
        f'<span class="redtech-save-state">● {save_state}</span></div>',
        unsafe_allow_html=True,
    )

    expected = len(reg)
    arrived = int((df["check_in"] != "").sum())
    inside = int((df["status"] == "inside").sum())
    with st.container(key="metrics"):
        c1, c2, c3 = st.columns(3)
        c1.metric("Expected", expected)
        c2.metric("Arrived", arrived)
        c3.metric("Inside now", inside)

    t_checkin, t_log, t_badges = st.tabs(["Check-in", "Log", "Badges"])

    with t_checkin:
        search_col, qr_col = st.columns([4, 1], gap="small")
        with search_col:
            q = st.text_input(
                "Search name or department",
                placeholder="Search name or department",
                label_visibility="collapsed",
                key="guest-search",
            ).strip().lower()
        with qr_col:
            with st.container(key="qr-capture"):
                photo = st.camera_input("📷 QR", label_visibility="collapsed", key="qr-photo")

        st.caption("Type a name to find someone, or tap QR to scan their code. Tap a person to check them in or out.")

        selected = st.session_state.get("selected_guest")
        if selected:
            if st.button("← Back to guests", key="back-to-guests", use_container_width=True):
                st.session_state.pop("selected_guest", None)
                st.rerun()
            person_panel(ws, df, selected)
        elif q:
            hits = reg[reg.apply(lambda r: q in f"{r['name']} {r.get('department','')} {r['id']}".lower(), axis=1)]
            if hits.empty:
                st.info("No match.")
            for _, guest in hits.head(12).iterrows():
                guest_card(df, guest)
        elif photo is not None:
            code = decode(photo.getvalue())
            if not code:
                st.warning("No QR detected — try again or use Search.")
            else:
                match = reg[reg["id"] == code]
                if match.empty:
                    match = reg[reg["id"] == "".join(filter(str.isdigit, code))]
                if match.empty:
                    st.error(f"QR '{code}' is not on the guest list.")
                else:
                    person_panel(ws, df, match["id"].iloc[0])

    with t_log:
        f = st.radio("Show", ["All arrived", "Still inside", "Left"], horizontal=True, label_visibility="collapsed")
        view = df[df["check_in"] != ""].copy()
        if f == "Still inside":
            view = view[view["status"] == "inside"]
        elif f == "Left":
            view = view[view["status"] == "left"]
        view = view.sort_values("check_in", ascending=False)
        st.dataframe(view[["name", "department", "check_in", "check_out", "status"]],
                     use_container_width=True, hide_index=True)
        st.caption(f"{arrived} of {expected} expected have arrived · {inside} still inside.")
        st.download_button("⬇️ Download CSV", data=df.to_csv(index=False).encode(),
                           file_name="eoy-attendance.csv", mime="text/csv", use_container_width=True)
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()

    with t_badges:
        st.caption("Guest badge list")
        st.dataframe(
            reg[["name", "department", "id"]],
            use_container_width=True,
            hide_index=True,
        )


if __name__ == "__main__":
    main()
