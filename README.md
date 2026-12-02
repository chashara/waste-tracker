# Caffitella Waste Tracker

A web app for tracking food waste in a restaurant group. Staff enter what was thrown away, the app works out what it cost from per-kilo ingredient prices, and the manager sees a dashboard that compares restaurants, ingredients and reasons over time.

I built it for real use at Caffitella, a Finnish restaurant company with six restaurants, and as a portfolio project.

**Live demo:** https://track-waste.onrender.com
The login page shows the demo manager password. API docs: https://waste-tracker-wyxp.onrender.com/docs

> **Note about the demo.** The demo runs on Render's **free plan**, so it has two limits:
> 1. The server goes to sleep when idle, so the **first load can take about a minute**.
> 2. The free plan has no permanent disk, so **all data disappears whenever the server restarts** (after it has been idle, and on every deploy). When it wakes up, it fills itself with fresh **fake demo data**. Anything you enter will not be kept. This is on purpose: the demo never holds real data.

## Screenshots

### Entering waste (no login needed)

| Enter waste | Ingredient search |
|---|---|
| ![Enter waste](docs/screenshots/01-enter-waste.png) | ![Ingredient search](docs/screenshots/02-ingredient-search.png) |

![Entry saved, with undo and today's entries](docs/screenshots/03-entry-saved.png)

### Manager login

![Manager login](docs/screenshots/08-login.png)

### Dashboard

![Dashboard](docs/screenshots/04-dashboard.png)

![Dashboard charts](docs/screenshots/05-dashboard-charts.png)

![Filter the dashboard by restaurant](docs/screenshots/09-dashboard-filter.png)

### Manage ingredients, export and danger zone

![Manage ingredients](docs/screenshots/06-manage-ingredients.png)

![Export and danger zone](docs/screenshots/07-export.png)

## What it does

**Staff (no login):**
- Pick a restaurant, search for an ingredient, enter the amount in kg, g or pieces, pick a reason and save.
- The cost is calculated live before saving. Quick-amount buttons make entering fast on a phone.
- Undo the last entry, see today's entries for the restaurant, delete a mistake.
- Add their own waste reasons (the built-in ones are Expired, Old and Other).

**Manager (password login):**
- Dashboard: total cost and weight, change against the previous period, restaurant comparison, most wasted ingredients (by cost or weight), reasons, and a daily trend. Filter by period and restaurant.
- Manage ingredients and prices: add, edit, delete, with prices per kg or per piece.
- Export a PDF report (summary, restaurant comparison, top ingredients, details) or a CSV for Excel.
- Delete custom reasons and, with typed confirmation, delete all waste entries.

## Design decisions

- **Price snapshot per entry.** Each waste entry stores the ingredient's price at the moment it was saved. Changing a price later only affects new entries, so past costs and reports never change by themselves.
- **Everything is stored in kilograms.** Entries in grams or pieces are converted on the server (pieces use the ingredient's grams-per-piece), so every report adds up the same way.
- **Staff and manager roles.** Only the manager can see the dashboard, change prices or export data. Staff can only enter waste. Login uses one manager password from an environment variable and a signed token that expires after 12 hours. Wrong guesses are rate limited, and the server refuses to run the manager features if no password is configured.
- **Exports made for Finnish Excel.** CSV uses a semicolon separator, decimal commas and a BOM, so it opens in columns with ä and ö intact. Repeated entries of the same ingredient on the same day are added together into one row. Cells that start with `=`, `+`, `-` or `@` are neutralised so typed text can never run as a formula. In the PDF, user-typed text is escaped.
- **Custom reasons with control.** Reasons are validated on the server and de-duplicated ignoring case. Older entries keep their original reason, so history stays valid.
- **Safe demo.** With `AUTO_SEED=1` an empty database fills itself with 90 days of invented data for six restaurant profiles. No real data or prices are in the repository.
- **Tested.** The pytest suite uses an in-memory SQLite database and covers cost calculation, validation, the dashboard queries, login, role protection, the CSV and PDF exports and the reasons feature.

## Tech stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic v2, SQLite, ReportLab (PDF), pytest
- **Frontend:** React, Vite, React Router, Recharts
- **Hosting:** Render (Web Service for the API, Static Site for the frontend)

```
React (Vite)  --HTTP/JSON-->  FastAPI  -->  SQLAlchemy  -->  SQLite
   Static Site                Web Service                   (PostgreSQL via DATABASE_URL)
```

## API overview

Interactive docs are at `/docs`.

| Who | Endpoints |
|---|---|
| Open | `GET /api/health`, `POST /api/auth/login`, `GET /api/restaurants`, `GET /api/ingredients`, `GET/POST /api/reasons`, `GET/POST /api/waste`, `DELETE /api/waste/{id}` |
| Manager | `POST/PATCH/DELETE /api/ingredients`, `DELETE /api/reasons`, `GET /api/stats/*`, `GET /api/export/waste.csv`, `GET /api/export/waste.pdf`, `DELETE /api/admin/waste` |

## Run it locally

**Backend**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export ADMIN_PASSWORD="choose-a-password"
python seed_demo.py              # optional: restaurants, ingredients and 90 days of demo data
uvicorn app.main:app --reload    # http://localhost:8000
```

**Frontend**

```bash
cd frontend
npm install
npm run dev                      # http://localhost:5173
```

**Tests**

```bash
cd backend
pytest
```

## Configuration

| Where | Variable | Purpose |
|---|---|---|
| Backend | `ADMIN_PASSWORD` | Manager password (required for the manager features) |
| Backend | `CLIENT_URL` | The frontend's address, for CORS (default `http://localhost:5173`) |
| Backend | `AUTO_SEED` | `1` fills an empty database with demo data on startup |
| Backend | `DATABASE_URL` | Optional. Defaults to a local SQLite file; set it to use PostgreSQL |
| Frontend | `VITE_API_URL` | The backend's address (set before the build) |
| Frontend | `VITE_LOGIN_HINT` | Optional text on the login page, used by the demo to show its password |

## Deployment

Two Render services from this repository:

1. **Web Service**, root `backend`. Build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
2. **Static Site**, root `frontend`. Build `npm install && npm run build`, publish `dist`, with a rewrite from `/*` to `/index.html`.

Set the variables from the table above on each service.

## Limitations and next steps

- **No permanent storage on the demo** (see the note at the top). A real deployment needs a persistent database: the app already reads `DATABASE_URL`, so the plan is hosted PostgreSQL.
- **One shared manager password.** Per-restaurant accounts and an audit log of who entered or deleted what would be the next step.
- **The login rate limiter lives in memory**, so it assumes a single server instance.
- Staff can delete entries (used for undo and fixing mistakes). A real deployment could limit that to recent entries.
- Possible additions: an Excel (.xlsx) export, a CI pipeline that runs the tests, and a Finnish interface.

## Privacy

The repository and the public demo contain **only invented data**. Real prices and waste data are kept out of Git and are never used in the demo.

---

Created by Chashara.