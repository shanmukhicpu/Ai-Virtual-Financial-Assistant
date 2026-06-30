# FinanceAI - AI-Powered Virtual Personal Finance Assistant

FinanceAI is a polished AI-enabled virtual finance assistant built as a modern Python + FastAPI backend with a rich frontend dashboard. It helps users:

- Analyze spending and categorize expenses with an ML-powered assistant.
- Track budgets and detect overspending in real time.
- Build savings goals and allocate funds automatically.
- Forecast future spending using historical patterns.
- Chat with a personalized finance assistant powered by built-in knowledge and account context.
- Monitor admin telemetry and user activity in a secured dashboard.

## Project Structure

- `backend/`
  - `main.py` — FastAPI backend with auth, transaction management, budgeting, savings, reports, chatbot, and admin metrics.
  - `auth.py` — JWT authentication, MFA simulation, and admin protection.
  - `ml_engine.py` — Expense categorization, spend forecasting, anomaly detection, and recommendation logic.
  - `chatbot.py` — Context-aware assistant with RAG-style financial knowledge.
  - `requirements.txt` — Python dependencies for the backend.
- `frontend/`
  - `index.html` — UI shell for the FinanceAI client app.
  - `styles.css` — Complete dark-themed dashboard styling.
  - `app.js` — Frontend state management, API integration, and interactive workflows.
- `run.ps1` — PowerShell launcher for environment setup and server startup.
- `documentation/finance_assistant_specification.md` — Project specification and feature list.

## Features

- Interactive dashboard presenting balances, spend summary, and health score.
- Transaction history with category editing and ML category prediction.
- Budget planner with progress bars, overspending warnings, and category controls.
- Savings goals management, fund allocation, and visual goal progress.
- Monthly spend forecasting and anomaly detection.
- Conversational chatbot for finance questions, budget checks, and savings recommendations.
- Admin metrics endpoints for total users, transaction volume, MFA adoption, and endpoint usage.
- Mock bank linking simulation to add bank accounts and populate sample transactions.

## Prerequisites

- Python 3.10 or newer
- PowerShell on Windows

## Installation & Run

1. Open PowerShell in the project root:

```powershell
cd c:\Users\kchan\OneDrive\Desktop\zoro
```

2. Run the startup script:

```powershell
.\run.ps1
```

3. If you prefer manual setup, use:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

4. Open the app in your browser at:

```text
http://127.0.0.1:8000/
```

## Commands to run every time

If you have already installed dependencies and only need to start the app for a new session, run:

```powershell
cd c:\Users\kchan\OneDrive\Desktop\zoro
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

If you want the app to open automatically after startup, use the launcher:

```powershell
.\run.ps1
```

## Demo Credentials

- Regular user:
  - Email: `user@finance.ai`
  - Password: `password123`
  - MFA Code: `123456`
- Admin user:
  - Email: `admin@finance.ai`
  - Password: `admin123`

## API Summary

- `POST /api/auth/register` — Register a new user and generate a demo MFA secret.
- `POST /api/auth/login` — Login and receive a bearer token.
- `GET /api/auth/me` — Retrieve current profile info.
- `POST /api/bank/link` — Simulate linking a bank account.
- `GET /api/transactions` — List synced transactions.
- `POST /api/transactions/categorize` — Update a transaction category.
- `POST /api/transactions/trigger-ml-categorization` — Predict category for a merchant name.
- `GET /api/budgets` — Retrieve user budgets.
- `POST /api/budgets` — Create or update a budget.
- `GET /api/savings` — List savings goals.
- `POST /api/savings` — Create a savings goal.
- `POST /api/savings/allocate` — Allocate checking funds to a savings goal.
- `POST /api/chatbot/message` — Chat with the AI assistant.
- `GET /api/reports/summary` — Get spending summary, forecast, and recommendations.
- `GET /api/reports/download` — Download transaction CSV.
- `GET /api/admin/metrics` — Admin-only metrics.
- `GET /api/admin/users` — Admin-only user profiles.

## Notes

- This app is built for demo and local development only.
- The AI components are local, with fallback keyword logic when scikit-learn is unavailable.
- The app mounts `frontend/` statically and serves the UI at the root URL.

## Troubleshooting

- If the browser does not open, manually visit `http://127.0.0.1:8000/`.
- If `uvicorn` is not available, run it with:
  `python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000`
- If login fails, verify the token code is `123456` for demo users.
