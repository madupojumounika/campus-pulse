# CampusPulse

A full-stack campus food ordering, group-split, and kitchen operations web application built with Flask, SQLite, scikit-learn, and vanilla JavaScript.

## Features

- **Public Storefront & Live Video Hero**: Browse campus kitchens, category carousels, specials, and full dish menus with Veg/Non-veg filtering before signing in.
- **Student Ordering**: Instant ("Right away") or scheduled class-break pre-orders, live cart steppers, 4-digit delivery OTPs, and monthly loyalty coupons (`SAVE10`, `SAVE25`, `FREEDEL`, `LOYAL15`).
- **Group Orders & Splits**: Create a shared hostel group cart with an invite code, track progress toward the 10% group discount (`₹400+`), and calculate equal splits automatically.
- **MealPass & Surplus Drops**: Daily, Weekly, and Monthly zero-fee MealPass plans, live campus food polls, and time-limited discounted surplus food boxes.
- **AI Food Assistant**: Optional Groq-powered natural-language menu search and pre-order draft builder (`/api/agent`).
- **Kitchen Partner Studio**: Live order queue (`Placed -> Accepted -> Preparing -> Ready -> Completed`), OTP handoff verification, Random Forest demand forecasting, menu price/stock controls, and surplus publishing.
- **College Admin Console**: Campus activity overview, live announcements, and date-filtered CSV order exports (`/api/report.csv`).

## Project Structure

```text
campuspulse_backend/
├── server.py           # Flask REST API, auth, SQLite persistence, ML forecast, Groq adapter
├── campuspulse.html    # Responsive storefront, styles, media reel, and client views
├── sync.js             # API client, session state, modals, and live polling
├── test_server.py      # Pytest integration suite
├── requirements.txt    # Python dependencies (flask, scikit-learn, pytest)
├── .env.example        # Environment variable template
├── .gitignore          # Git exclusions (.env, .venv, *.db, caches)
└── images/menu/        # Local food photography and vector assets
```

## Quick Start

### WSL / Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python server.py
```

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python server.py
```

Open **http://127.0.0.1:5000** in your browser.

## Environment Variables

Set variables in your shell before running `python server.py` (see `.env.example`):

| Variable | Default | Description |
|---|---|---|
| `HOST` | `127.0.0.1` | Bind address (`DEMO_PASSWORD` is required if changed from `127.0.0.1`) |
| `DEMO_PASSWORD` | `demo123` | Seeded password for local demo accounts |
| `GROQ_API_KEY` | — | Optional API key from `console.groq.com` to enable Ask AI |
| `AGENT_MODEL` | `openai/gpt-oss-20b` | Optional Groq model override |

## Seeded Accounts

- **Students**: `student1`, `student2`
- **Kitchens**: `restaurant` (Annapurna Mess), `rollpoint`, `biryani`, `slice`, `wokstop`, `sweetsip`
- **Admin**: `admin`

## Running Tests

```bash
pytest
```
