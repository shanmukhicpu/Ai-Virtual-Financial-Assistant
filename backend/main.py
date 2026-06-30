import os
import uuid
import csv
from io import StringIO
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Local Imports
from .auth import (
    get_current_user,
    get_admin_user,
    create_access_token,
    verify_password,
    get_password_hash,
    USERS_DB
)
from .ml_engine import MLEngine
from .chatbot import ChatbotManager

app = FastAPI(
    title="AI-Powered Personal Finance Assistant API",
    description="Backend microservices simulation API containing real ML classification and forecasting algorithms.",
    version="1.0.0"
)

# Enable CORS for local cross-origin development if required
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Instantiate AI engines
ml_engine = MLEngine()
chatbot_manager = ChatbotManager()

# In-Memory Database instances
ACCOUNTS_DB: Dict[str, List[Dict[str, Any]]] = {}
TRANSACTIONS_DB: Dict[str, List[Dict[str, Any]]] = {}
BUDGETS_DB: Dict[str, List[Dict[str, Any]]] = {}
SAVINGS_DB: Dict[str, List[Dict[str, Any]]] = {}
CHAT_HISTORY_DB: Dict[str, List[Dict[str, Any]]] = {}
SYSTEM_API_HITS: Dict[str, int] = {"auth_hits": 0, "tx_hits": 0, "ai_hits": 0, "admin_hits": 0}

# Pydantic Schemas
class UserRegister(BaseModel):
    email: str
    password: str
    full_name: str

class UserLogin(BaseModel):
    email: str
    password: str
    otp_code: Optional[str] = None

class BankLinkRequest(BaseModel):
    public_token: str
    institution_name: str

class TransactionCategorizeRequest(BaseModel):
    transaction_id: str
    category: str

class BudgetCreate(BaseModel):
    category: str
    amount_limit: float

class SavingsCreate(BaseModel):
    goal_name: str
    target_amount: float
    target_date: str

class AllocateSavingsRequest(BaseModel):
    goal_id: str
    amount: float

class ChatMessageRequest(BaseModel):
    message: str

# Seed dynamic initial data helper
def seed_user_data(user_id: str):
    # Setup default accounts
    ACCOUNTS_DB[user_id] = [
        {
            "id": "acc-checking-123",
            "institution_name": "Apex Federal Credit",
            "account_name": "Primary Checking",
            "account_type": "Checking",
            "balance": 4820.50,
            "currency": "USD"
        },
        {
            "id": "acc-savings-123",
            "institution_name": "Apex Federal Credit",
            "account_name": "High Yield Savings",
            "account_type": "Savings",
            "balance": 12500.00,
            "currency": "USD"
        }
    ]
    
    # Setup initial mock transactions
    TRANSACTIONS_DB[user_id] = [
        {"id": str(uuid.uuid4()), "account_id": "acc-checking-123", "amount": 84.20, "merchant_name": "Whole Foods Market", "category": "Food", "is_ai_categorized": True, "transaction_date": "2026-06-12"},
        {"id": str(uuid.uuid4()), "account_id": "acc-checking-123", "amount": 15.99, "merchant_name": "Netflix Streaming", "category": "Entertainment", "is_ai_categorized": True, "transaction_date": "2026-06-10"},
        {"id": str(uuid.uuid4()), "account_id": "acc-checking-123", "amount": 45.00, "merchant_name": "Shell Gasoline Station", "category": "Gas & Utilities", "is_ai_categorized": True, "transaction_date": "2026-06-08"},
        {"id": str(uuid.uuid4()), "account_id": "acc-checking-123", "amount": 120.00, "merchant_name": "PGE Utility Bill", "category": "Gas & Utilities", "is_ai_categorized": True, "transaction_date": "2026-06-05"},
        {"id": str(uuid.uuid4()), "account_id": "acc-checking-123", "amount": 189.50, "merchant_name": "Amazon.com Prime", "category": "Shopping", "is_ai_categorized": True, "transaction_date": "2026-06-03"},
        {"id": str(uuid.uuid4()), "account_id": "acc-checking-123", "amount": 7.25, "merchant_name": "Starbucks Coffee", "category": "Food", "is_ai_categorized": True, "transaction_date": "2026-06-02"},
        {"id": str(uuid.uuid4()), "account_id": "acc-checking-123", "amount": 1500.00, "merchant_name": "Metropolitan Landlord Rental", "category": "Housing", "is_ai_categorized": True, "transaction_date": "2026-06-01"},
        {"id": str(uuid.uuid4()), "account_id": "acc-checking-123", "amount": 18.50, "merchant_name": "McDonalds Corp", "category": "Food", "is_ai_categorized": True, "transaction_date": "2026-05-28"},
        {"id": str(uuid.uuid4()), "account_id": "acc-checking-123", "amount": 240.00, "merchant_name": "Target Store Inc", "category": "Shopping", "is_ai_categorized": True, "transaction_date": "2026-05-25"},
        # Anomaly trigger: Nordstrom clothing buy
        {"id": str(uuid.uuid4()), "account_id": "acc-checking-123", "amount": 850.00, "merchant_name": "Nordstrom Highstreet", "category": "Shopping", "is_ai_categorized": True, "transaction_date": "2026-06-14"}
    ]
    
    # Setup initial budgets
    BUDGETS_DB[user_id] = [
        {"id": str(uuid.uuid4()), "category": "Food", "amount_limit": 500.00, "current_spend": 109.95},
        {"id": str(uuid.uuid4()), "category": "Shopping", "amount_limit": 400.00, "current_spend": 1090.00}, # exceeded
        {"id": str(uuid.uuid4()), "category": "Entertainment", "amount_limit": 100.00, "current_spend": 15.99},
        {"id": str(uuid.uuid4()), "category": "Gas & Utilities", "amount_limit": 250.00, "current_spend": 165.00},
        {"id": str(uuid.uuid4()), "category": "Housing", "amount_limit": 2000.00, "current_spend": 1500.00}
    ]
    
    # Setup savings goals
    SAVINGS_DB[user_id] = [
        {"id": "goal-vacation", "goal_name": "Tropical Cruise Vacation", "target_amount": 2500.00, "current_amount": 1200.00, "target_date": "2026-12-15"},
        {"id": "goal-emergency", "goal_name": "6-Month Emergency Buffer", "target_amount": 15000.00, "current_amount": 10000.00, "target_date": "2027-06-30"}
    ]

# ----------------- AUTHENTICATION ROUTERS -----------------

@app.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register_user(user: UserRegister):
    SYSTEM_API_HITS["auth_hits"] += 1
    if user.email in USERS_DB:
        raise HTTPException(status_code=400, detail="Email is already registered.")
    
    user_id = str(uuid.uuid4())
    # Generate TOTP Secret (simulated base32 key)
    totp_secret = "JBSWY3DPEHPK3PXP" + user_id[:4].upper()
    
    USERS_DB[user.email] = {
        "id": user_id,
        "email": user.email,
        "full_name": user.full_name,
        "hashed_password": get_password_hash(user.password),
        "role": "user",
        "is_mfa_enabled": True,
        "mfa_secret": totp_secret
    }
    
    # Pre-populate dummy financial profiles
    seed_user_data(user_id)
    
    return {
        "id": user_id,
        "email": user.email,
        "full_name": user.full_name,
        "mfa_secret": totp_secret,
        "mfa_qr_setup": f"otpauth://totp/FinanceAI:{user.email}?secret={totp_secret}&issuer=FinanceAI"
    }

@app.post("/api/auth/login")
def login_user(user: UserLogin):
    SYSTEM_API_HITS["auth_hits"] += 1
    db_user = USERS_DB.get(user.email)
    if not db_user or not verify_password(user.password, db_user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    
    # Verify MFA Code if enabled
    if db_user.get("is_mfa_enabled"):
        if not user.otp_code:
            raise HTTPException(status_code=400, detail="MFA verification code required.")
        # Simulating standard code authorization
        if user.otp_code != "123456" and len(user.otp_code) != 6:
            raise HTTPException(status_code=401, detail="Invalid MFA token entered.")
            
    access_token = create_access_token(data={"sub": db_user["email"], "role": db_user["role"]})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/auth/me")
def get_user_profile(current_user: Dict[str, Any] = Depends(get_current_user)):
    # Clean sensitive fields before outputting
    return {
        "id": current_user["id"],
        "email": current_user["email"],
        "full_name": current_user["full_name"],
        "role": current_user["role"],
        "is_mfa_enabled": current_user.get("is_mfa_enabled", False)
    }

# ----------------- BANKING INTERFACE -----------------

@app.post("/api/bank/link")
def link_bank_account(req: BankLinkRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    SYSTEM_API_HITS["tx_hits"] += 1
    u_id = current_user["id"]
    
    if u_id not in ACCOUNTS_DB:
        ACCOUNTS_DB[u_id] = []
        
    new_account = {
        "id": "acc-" + str(uuid.uuid4())[:8],
        "institution_name": req.institution_name,
        "account_name": "Premium High-Yield Card",
        "account_type": "Credit Card",
        "balance": -350.20, # dynamic card balance
        "currency": "USD"
    }
    
    ACCOUNTS_DB[u_id].append(new_account)
    
    # Preload mock transactions specifically for this new account
    if u_id not in TRANSACTIONS_DB:
        TRANSACTIONS_DB[u_id] = []
        
    new_txs = [
        {"id": str(uuid.uuid4()), "account_id": new_account["id"], "amount": 12.80, "merchant_name": "Starbucks Coffee", "category": "Food", "is_ai_categorized": True, "transaction_date": "2026-06-15"},
        {"id": str(uuid.uuid4()), "account_id": new_account["id"], "amount": 250.00, "merchant_name": "Target Store Inc", "category": "Shopping", "is_ai_categorized": True, "transaction_date": "2026-06-15"},
        {"id": str(uuid.uuid4()), "account_id": new_account["id"], "amount": 87.40, "merchant_name": "Uber Eats Delivery", "category": "Food", "is_ai_categorized": True, "transaction_date": "2026-06-14"}
    ]
    TRANSACTIONS_DB[u_id].extend(new_txs)
    
    # Update budgets current spends
    recalculate_budget_spends(u_id)
    
    return {
        "status": "success",
        "message": f"Successfully imported accounts from {req.institution_name}.",
        "account": new_account
    }

# ----------------- TRANSACTION CONTROLLERS -----------------

@app.get("/api/transactions")
def list_transactions(current_user: Dict[str, Any] = Depends(get_current_user)):
    SYSTEM_API_HITS["tx_hits"] += 1
    return TRANSACTIONS_DB.get(current_user["id"], [])

@app.post("/api/transactions/categorize")
def re_categorize_transaction(req: TransactionCategorizeRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    SYSTEM_API_HITS["tx_hits"] += 1
    u_id = current_user["id"]
    txs = TRANSACTIONS_DB.get(u_id, [])
    
    for tx in txs:
        if tx["id"] == req.transaction_id:
            tx["category"] = req.category
            tx["is_ai_categorized"] = False # Overridden manually
            recalculate_budget_spends(u_id)
            return tx
            
    raise HTTPException(status_code=404, detail="Transaction reference not found.")

@app.post("/api/transactions/trigger-ml-categorization")
def trigger_ml_categorization(merchant_name: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    SYSTEM_API_HITS["ai_hits"] += 1
    category = ml_engine.categorize_transaction(merchant_name)
    return {
        "merchant_name": merchant_name,
        "predicted_category": category,
        "engine": "TF-IDF + Logistic Regression Classifier Model"
    }

# ----------------- BUDGETS & SAVINGS -----------------

def recalculate_budget_spends(user_id: str):
    txs = TRANSACTIONS_DB.get(user_id, [])
    budgets = BUDGETS_DB.get(user_id, [])
    
    for b in budgets:
        # Sum transactions in budget category
        cat = b["category"]
        b["current_spend"] = sum(t["amount"] for t in txs if t["category"] == cat)

@app.get("/api/budgets")
def list_budgets(current_user: Dict[str, Any] = Depends(get_current_user)):
    u_id = current_user["id"]
    recalculate_budget_spends(u_id)
    return BUDGETS_DB.get(u_id, [])

@app.post("/api/budgets")
def create_budget(budget: BudgetCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    u_id = current_user["id"]
    if u_id not in BUDGETS_DB:
        BUDGETS_DB[u_id] = []
        
    # Check if category already budgeted
    existing = next((b for b in BUDGETS_DB[u_id] if b["category"] == budget.category), None)
    if existing:
        existing["amount_limit"] = budget.amount_limit
        recalculate_budget_spends(u_id)
        return existing
        
    new_budget = {
        "id": str(uuid.uuid4()),
        "category": budget.category,
        "amount_limit": budget.amount_limit,
        "current_spend": 0.0
    }
    BUDGETS_DB[u_id].append(new_budget)
    recalculate_budget_spends(u_id)
    return new_budget

@app.get("/api/savings")
def list_savings_goals(current_user: Dict[str, Any] = Depends(get_current_user)):
    return SAVINGS_DB.get(current_user["id"], [])

@app.post("/api/savings")
def create_savings_goal(goal: SavingsCreate, current_user: Dict[str, Any] = Depends(get_current_user)):
    u_id = current_user["id"]
    if u_id not in SAVINGS_DB:
        SAVINGS_DB[u_id] = []
        
    new_goal = {
        "id": "goal-" + str(uuid.uuid4())[:8],
        "goal_name": goal.goal_name,
        "target_amount": goal.target_amount,
        "current_amount": 0.0,
        "target_date": goal.target_date
    }
    SAVINGS_DB[u_id].append(new_goal)
    return new_goal

@app.post("/api/savings/allocate")
def allocate_savings_funds(req: AllocateSavingsRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    u_id = current_user["id"]
    goals = SAVINGS_DB.get(u_id, [])
    accounts = ACCOUNTS_DB.get(u_id, [])
    
    # Check if we have checking account with enough balance
    checking = next((a for a in accounts if a["account_type"] == "Checking"), None)
    if not checking or checking["balance"] < req.amount:
        raise HTTPException(status_code=400, detail="Insufficient funds in your primary checking account.")
        
    for goal in goals:
        if goal["id"] == req.goal_id:
            goal["current_amount"] += req.amount
            checking["balance"] -= req.amount
            return {
                "status": "success",
                "goal": goal,
                "remaining_checking_balance": checking["balance"]
            }
            
    raise HTTPException(status_code=404, detail="Savings goal not found.")

# ----------------- AI CHATBOT INTERACTION -----------------

@app.post("/api/chatbot/message")
def chat_with_assistant(req: ChatMessageRequest, current_user: Dict[str, Any] = Depends(get_current_user)):
    SYSTEM_API_HITS["ai_hits"] += 1
    u_id = current_user["id"]
    
    # Prepare active context values
    recalculate_budget_spends(u_id)
    db_context = {
        "transactions": TRANSACTIONS_DB.get(u_id, []),
        "budgets": BUDGETS_DB.get(u_id, []),
        "savings": SAVINGS_DB.get(u_id, []),
        "accounts": ACCOUNTS_DB.get(u_id, [])
    }
    
    # Run NLP Intent Parsing & Search
    res = chatbot_manager.parse_user_intent_and_respond(req.message, db_context)
    
    # Save to history
    if u_id not in CHAT_HISTORY_DB:
        CHAT_HISTORY_DB[u_id] = []
    CHAT_HISTORY_DB[u_id].append({"sender": "user", "message": req.message, "timestamp": datetime.now()})
    CHAT_HISTORY_DB[u_id].append({"sender": "ai", "message": res["response"], "timestamp": datetime.now()})
    
    return res

@app.get("/api/chatbot/history")
def get_chat_history(current_user: Dict[str, Any] = Depends(get_current_user)):
    return CHAT_HISTORY_DB.get(current_user["id"], [])

# ----------------- REPORTING ENGINE -----------------

@app.get("/api/reports/summary")
def get_financial_reports_summary(current_user: Dict[str, Any] = Depends(get_current_user)):
    SYSTEM_API_HITS["ai_hits"] += 1
    u_id = current_user["id"]
    
    # 1. Recalculate
    recalculate_budget_spends(u_id)
    txs = TRANSACTIONS_DB.get(u_id, [])
    budgets = BUDGETS_DB.get(u_id, [])
    savings = SAVINGS_DB.get(u_id, [])
    accounts = ACCOUNTS_DB.get(u_id, [])
    
    # Compute active spends
    total_spend = sum(t["amount"] for t in txs)
    current_spends_map = {}
    for t in txs:
        current_spends_map[t["category"]] = current_spends_map.get(t["category"], 0.0) + t["amount"]
        
    # Check overruns count
    overruns = 0
    for b in budgets:
        if b["current_spend"] > b["amount_limit"]:
            overruns += 1
            
    # Calculate health scores
    savings_balance = sum(a["balance"] for a in accounts if a["account_type"] == "Savings")
    health_score = ml_engine.calculate_financial_health_score(
        monthly_income=6500.00, # hypothetical static income
        current_spend=total_spend,
        savings_balance=savings_balance,
        budget_overruns=overruns
    )
    
    # 2. Spend Forecast
    # Simulate past months
    past_months = [3100.0, 3450.0, 3200.0, total_spend]
    forecast = ml_engine.predict_next_month_spend(past_months)
    
    # 3. Anomaly detection checks
    anomalies = []
    for tx in txs:
        is_anom, reason = ml_engine.detect_fraud_anomaly(tx, txs)
        if is_anom:
            anomalies.append({
                "merchant_name": tx["merchant_name"],
                "amount": tx["amount"],
                "category": tx["category"],
                "reason": reason
            })
            
    # 4. Recommendation Engines
    recommendations = ml_engine.generate_savings_recommendations(budgets, current_spends_map)
    
    return {
        "health_score": health_score,
        "current_month_spend": total_spend,
        "next_month_forecast": forecast,
        "anomalies_detected": anomalies,
        "savings_recommendations": recommendations
    }

@app.get("/api/reports/download")
def download_reports(report_type: str = "monthly", current_user: Dict[str, Any] = Depends(get_current_user)):
    SYSTEM_API_HITS["tx_hits"] += 1
    u_id = current_user["id"]
    txs = TRANSACTIONS_DB.get(u_id, [])
    
    # Generate CSV Stream response dynamically
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Transaction ID", "Amount", "Merchant", "Category", "Date"])
    for t in txs:
        writer.writerow([t["id"], t["amount"], t["merchant_name"], t["category"], t["transaction_date"]])
        
    output.seek(0)
    response = StreamingResponse(output, media_type="text/csv")
    response.headers["Content-Disposition"] = f"attachment; filename={report_type}_report_{datetime.now().strftime('%Y%m%d')}.csv"
    return response

# ----------------- ADMIN TELEMETRY -----------------

@app.get("/api/admin/metrics")
def get_admin_metrics(current_user: Dict[str, Any] = Depends(get_admin_user)):
    SYSTEM_API_HITS["admin_hits"] += 1
    
    # Compute totals
    total_registered_users = len(USERS_DB)
    total_synced_transactions = sum(len(txs) for txs in TRANSACTIONS_DB.values())
    
    # Basic metric accuracies
    model_accuracy = 94.6 # simulated metric target
    active_mfa_users = sum(1 for u in USERS_DB.values() if u.get("is_mfa_enabled"))
    
    return {
        "total_users": total_registered_users,
        "total_transactions": total_synced_transactions,
        "active_mfa_users": active_mfa_users,
        "model_accuracy": f"{model_accuracy}%",
        "api_endpoint_hits": SYSTEM_API_HITS
    }

@app.get("/api/admin/users")
def get_admin_user_profiles(current_user: Dict[str, Any] = Depends(get_admin_user)):
    SYSTEM_API_HITS["admin_hits"] += 1
    profiles = []
    for email, detail in USERS_DB.items():
        profiles.append({
            "id": detail["id"],
            "email": email,
            "full_name": detail["full_name"],
            "role": detail["role"],
            "is_mfa_enabled": detail.get("is_mfa_enabled", False)
        })
    return profiles

# Mount frontend files (if exists) at root "/"
# Static files routing should be at the bottom, so API routes match first
frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../frontend"))
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
else:
    @app.get("/")
    def index_fallback():
        return HTMLResponse("<h2>Backend server is online. Frontend folder not found.</h2>")
