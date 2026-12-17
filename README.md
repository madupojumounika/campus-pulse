# 🍽️ CampusPulse

A full-stack campus food ordering, group-split, and kitchen operations web app built with **Flask**, **SQLite**, **scikit-learn**, and **vanilla JavaScript**.

🔗 **Live Demo:** [https://campus-pulse-mavp.onrender.com/](https://campus-pulse-mavp.onrender.com/)

---

## ✨ Features

- 🏪 **Storefront & Menus:** Browse 6 campus kitchens, filter Veg/Non-veg, and explore dish categories before signing in.
- 🛒 **Smart Ordering:** Order right away or pre-order for class breaks with 4-digit delivery OTPs and monthly coupons (`SAVE10`, `SAVE25`, `FREEDEL`, `LOYAL15`).
- 👥 **Group Orders & Splits:** Share an invite code to unlock 10% off orders `₹400+` with automatic equal splits.
- 🎟️ **MealPass & Surplus Drops:** Daily/Weekly/Monthly zero-fee MealPass plans, campus polls, and discounted surplus boxes.
- 🤖 **AI Food Assistant:** Optional Groq-powered natural-language menu search and pre-order draft builder (`/api/agent`).
- 👨‍🍳 **Kitchen Studio:** Live order queue, OTP verification, Random Forest demand forecasting, price/stock controls, and surplus publishing.
- 🛠️ **Admin & Cloud:** Campus announcements, CSV exports (`/api/report.csv`), and optional AWS S3 image/backup storage (`/api/backup`).

---

## 🗂️ Project Structure

```text
campuspulse_backend/
├── server.py           # Flask API, auth, SQLite storage, ML forecast, Groq & S3 adapters
├── campuspulse.html    # Storefront UI, styles, and client views
├── sync.js             # API client, session handling, modals, and live polling
├── test_server.py      # Pytest integration suite
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template
└── images/menu/        # Local food photos and SVG assets
```

---

## 🚀 Quick Start

### 🐧 WSL / Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python server.py
```

### 🪟 Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python server.py
```

Open **http://127.0.0.1:5000** in your browser.

---

## ⚙️ Environment Variables

Copy `.env.example` to `.env` and configure as needed:

| Variable | Default | Description |
|---|---|---|
| `HOST` | `127.0.0.1` | Bind address (`DEMO_PASSWORD` required if exposed publicly) |
| `DEMO_PASSWORD` | `demo123` | Password for seeded demo accounts |
| `GROQ_API_KEY` | — | Optional Groq API key to enable Ask AI |
| `AGENT_MODEL` | `openai/gpt-oss-20b` | Optional Groq model override |
| `S3_BUCKET` | — | Optional AWS S3 bucket for images, CSV archives & DB backups |
| `AWS_REGION` | `ap-south-1` | AWS region when `S3_BUCKET` is set |
| `TRUST_PROXY` | `0` | Set to `1` behind a reverse proxy |

---

## 🔐 Demo Accounts

Default password: `demo123` (unless `DEMO_PASSWORD` is set)

- 🎓 **Students:** `student1`, `student2`
- 🍳 **Kitchens:** `restaurant`, `rollpoint`, `biryani`, `slice`, `wokstop`, `sweetsip`
- 🏛️ **Admin:** `admin`

---

## 🧪 Running Tests

```bash
pytest
```
