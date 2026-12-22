# EOY Party Check-In — shared, no-account version

A web app **anyone can use from a link** (no Claude or any account needed). Find
a guest by **searching their name** or **scanning their QR code with the camera**,
tap **Check In** / **Check Out**, and every action is saved to **one Google Sheet
you own** — so several people at the door share the same live record, and you can
download a CSV anytime. Free to run on Streamlit Community Cloud.

Everything in `eoy-qr.zip` (the QR codes) still works — the codes hold each
guest's ID, which is what this app matches.

---

## One-time setup (~15–20 min)

### 1. Put the files on GitHub
Create a free account at github.com, make a new repository, and upload:
`app.py`, `requirements.txt`, `packages.txt`, `registrants.csv`.
(Don't upload the `.streamlit/secrets.toml` — you'll paste secrets in Streamlit instead.)

### 2. Make the Google Sheet
Create a blank Google Sheet. From its URL, copy the **key** — the long code
between `/d/` and `/edit`:
`https://docs.google.com/spreadsheets/d/`**`THIS_PART`**`/edit`
The app creates and fills a tab called `attendance` automatically on first run.

### 3. Create a Google service account (so the app can write to the Sheet)
1. Go to console.cloud.google.com → create a project (any name).
2. **APIs & Services → Library** → search **Google Sheets API** → **Enable**.
3. **APIs & Services → Credentials → Create credentials → Service account** →
   give it a name → Done.
4. Open that service account → **Keys → Add key → Create new key → JSON**.
   A `.json` file downloads. Keep it safe.
5. Open the `.json`, copy the **client_email** value, and in your Google Sheet
   click **Share** and share it with that email as **Editor**.

### 4. Deploy on Streamlit
1. Go to share.streamlit.io → sign in with GitHub → **New app** → pick your repo
   → main file `app.py` → **Deploy**.
2. Open the app's **⋮ → Settings → Secrets** and paste the following, filled in
   from your JSON file and Sheet key (this is exactly the format in
   `.streamlit/secrets.toml` in this folder):

```toml
app_password = "choose-a-staff-password"
sheet_key = "your-google-sheet-key"

[gcp_service_account]
type = "service_account"
project_id = "..."
private_key_id = "..."
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "...@...iam.gserviceaccount.com"
client_id = "..."
token_uri = "https://oauth2.googleapis.com/token"
```

Copy each value from the JSON. Keep the `private_key` on one line with the
`\n`s exactly as they appear in the JSON.

3. Save. The app restarts and you get a link like `redtech-eoy.streamlit.app`.

### If the app says it is in local test mode
That notice appears when the running app cannot see `gcp_service_account` or
`sheet_key`. Streamlit Community Cloud does not use your local
`.streamlit/secrets.toml`; add both values in the deployed app's **Settings →
Secrets**. If the notice remains after saving, restart the app and check that
the secret names match the TOML example above. Never share the private key in
chat.

---

## Using it
- Send the link to anyone running check-in — **no account needed**, they just
  enter the staff password you set.
- **Check-in tab**: search for a guest, tap their card, then Check In / Check
  Out. The guest panel enables the valid action and offers undo. Tap **QR** to
  open the camera; mobile devices request the rear camera by default, while
  desktop browsers can choose an image.
- **Log tab**: filter All / Still inside / Left, copy or **Download CSV** for
  the current view, and see who hasn't left yet. Clearing check-in data requires
  typing `RESET`; it resets attendance rows but keeps the guest roster.
- **Badges tab**: view and print local QR badges for expected guests. Each QR
  contains only the guest ID.

Everyone using the link writes to the same Sheet, so the record stays complete
across all the phones at the door.

## If your guest list changes
Edit `registrants.csv` (keep `id, name, department, email, attending`), push to
GitHub, and the app picks it up. Use unique numeric IDs; `attending` accepts
`true`/`false` (or `yes`/`no`) and defaults to true when omitted. New people
also need rows in the Sheet — easiest is to add them to `registrants.csv` before
your first run, or add a row to the `attendance` tab manually. Tell me and I
can adjust the app to auto-add new registrants.

## Test it locally first (optional)
```bash
pip install -r requirements.txt
streamlit run app.py
```
Without the Google secrets it runs in local mode (data on your machine only) so
you can click around before deploying.
