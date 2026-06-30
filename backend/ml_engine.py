import numpy as np
import pandas as pd
from typing import List, Dict, Any, Tuple
import re

# We will import scikit-learn. If it fails for any reason during cold start, we provide a robust fallback.
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False

# Seed dataset for Expense Categorization Training
TRAINING_DATA = [
    ("Whole Foods Market", "Food"),
    ("Trader Joe's", "Food"),
    ("Kroger Groceries", "Food"),
    ("McDonalds Corp", "Food"),
    ("Starbucks Coffee", "Food"),
    ("Uber Eats Delivery", "Food"),
    ("Dominos Pizza", "Food"),
    ("Walmart Supercenter", "Shopping"),
    ("Target Store Inc", "Shopping"),
    ("Amazon.com Prime", "Shopping"),
    ("Netflix Streaming", "Entertainment"),
    ("Spotify Music Premium", "Entertainment"),
    ("Steam Games Store", "Entertainment"),
    ("Shell Gasoline Station", "Gas & Utilities"),
    ("Chevron Fuel", "Gas & Utilities"),
    ("PGE Utility Bill", "Gas & Utilities"),
    ("Comcast Xfinity Internet", "Gas & Utilities"),
    ("Metropolitan Landlord Rental", "Housing"),
    ("Chase Home Mortgage", "Housing"),
    ("LA Fitness Club Membership", "Health & Wellness"),
    ("CVS Pharmacy", "Health & Wellness"),
    ("Walgreens Rx", "Health & Wellness")
]

class MLEngine:
    def __init__(self):
        self.model = None
        self.is_trained = False
        self.categories = list(set([item[1] for item in TRAINING_DATA]))
        self.train_categorizer()

    def train_categorizer(self):
        if not HAS_SKLEARN:
            print("scikit-learn not installed. Running in Rule-Based Categorization mode.")
            return
        
        try:
            texts = [item[0] for item in TRAINING_DATA]
            labels = [item[1] for item in TRAINING_DATA]
            
            # Simple NLP Pipeline
            self.model = Pipeline([
                ('tfidf', TfidfVectorizer(ngram_range=(1, 2), lowercase=True)),
                ('clf', LogisticRegression(C=1.0, max_iter=200))
            ])
            self.model.fit(texts, labels)
            self.is_trained = True
            print("ML Expense Categorization model trained successfully.")
        except Exception as e:
            print(f"Failed to train ML model: {e}. Falling back to Rule-Based Categorization.")
            self.is_trained = False

    def categorize_transaction(self, merchant_name: str) -> str:
        """
        Predicts category using TF-IDF + Logistic Regression model.
        Falls back to keyword matching if ML model is offline.
        """
        if self.is_trained and self.model is not None:
            try:
                pred = self.model.predict([merchant_name])[0]
                return pred
            except Exception:
                pass

        # Fallback keyword rules (Rule-Based Engine)
        m_name = merchant_name.lower()
        if any(w in m_name for w in ["food", "market", "grocery", "cafe", "restaurant", "starbucks", "mcdonald", "eats", "pizza", "baker"]):
            return "Food"
        if any(w in m_name for w in ["walmart", "target", "amazon", "macy", "mall", "nordstrom", "shopping", "store"]):
            return "Shopping"
        if any(w in m_name for w in ["netflix", "spotify", "hbo", "steam", "disney", "theatre", "show", "cinema", "music"]):
            return "Entertainment"
        if any(w in m_name for w in ["gas", "fuel", "shell", "chevron", "utility", "electric", "power", "internet", "comcast", "water", "phone", "verizon"]):
            return "Gas & Utilities"
        if any(w in m_name for w in ["rent", "landlord", "mortgage", "housing", "apartment", "realty"]):
            return "Housing"
        if any(w in m_name for w in ["gym", "fitness", "pharmacy", "cvs", "walgreens", "doctor", "health", "hospital"]):
            return "Health & Wellness"
        
        return "Miscellaneous"

    def predict_next_month_spend(self, monthly_history: List[float]) -> float:
        """
        Predicts the next month's total spending using Linear Regression on past histories.
        """
        if len(monthly_history) < 2:
            return np.mean(monthly_history) if monthly_history else 0.0
        
        x = np.array(range(len(monthly_history))).reshape(-1, 1)
        y = np.array(monthly_history)
        
        # Calculate Slope and Intercept manually to avoid scikit-learn dependency issues
        n = len(monthly_history)
        x_mean = np.mean(x)
        y_mean = np.mean(y)
        
        numerator = sum((x[i] - x_mean) * (y[i] - y_mean) for i in range(n))
        denominator = sum((x[i] - x_mean)**2 for i in range(n))
        
        if denominator == 0:
            return y_mean
            
        slope = numerator / denominator
        intercept = y_mean - slope * x_mean
        
        # Return next timestep prediction
        next_spend = float(slope * n + intercept)
        return max(0.0, next_spend)

    def generate_savings_recommendations(self, budgets: List[Dict[str, Any]], current_spends: Dict[str, float]) -> List[str]:
        """
        Examines categories where spending is approaching/exceeding limits and offers tailored advice.
        """
        recs = []
        for b in budgets:
            category = b["category"]
            limit = b["amount_limit"]
            spend = current_spends.get(category, 0.0)
            
            if spend > limit:
                recs.append(f"CRITICAL: You have exceeded your {category} budget by ${spend - limit:.2f}. Consider halting non-essential shopping immediately.")
            elif spend > 0.8 * limit:
                recs.append(f"WARNING: You have used {spend/limit*100:.1f}% of your {category} budget. Restricting dining out or subscription renewals is recommended.")
                
        # Heuristics based advice
        food_spend = current_spends.get("Food", 0.0)
        shopping_spend = current_spends.get("Shopping", 0.0)
        
        if food_spend > 500:
            recs.append("Food spending is higher than average. Meal prep or grocery shopping at local markets rather than delivery services can save up to $150/month.")
        if shopping_spend > 300:
            recs.append("Shopping expenses are rising. Wait 48 hours before non-essential purchases to reduce impulse spending by 30%.")
            
        if not recs:
            recs.append("Financial status optimal. You are maintaining healthy spending limits across all categories. Try allocating an extra 5% of monthly income to your savings goal.")
            
        return recs

    def calculate_financial_health_score(self, monthly_income: float, current_spend: float, savings_balance: float, budget_overruns: int) -> int:
        """
        Heuristic-driven scoring from 0 to 100.
        Factors: Savings rate, budget discipline, and safety buffer.
        """
        if monthly_income <= 0:
            return 0
            
        savings_rate = (monthly_income - current_spend) / monthly_income
        safety_buffer = savings_balance / max(current_spend, 1.0)
        
        score = 50  # baseline
        
        # Savings Rate influence (-20 to +25)
        if savings_rate >= 0.2:
            score += 25
        elif savings_rate >= 0.1:
            score += 15
        elif savings_rate < 0:
            score -= 20
            
        # Safety Buffer influence (Months of living expenses)
        if safety_buffer >= 6.0:
            score += 25
        elif safety_buffer >= 3.0:
            score += 15
        elif safety_buffer < 1.0:
            score -= 10
            
        # Overruns penalty
        score -= min(30, budget_overruns * 10)
        
        return int(np.clip(score, 0, 100))

    def detect_fraud_anomaly(self, transaction: Dict[str, Any], history: List[Dict[str, Any]]) -> Tuple[bool, str]:
        """
        Determines if a transaction amount is statistically anomalous (Z-Score > 3).
        """
        category = transaction.get("category")
        amount = transaction.get("amount", 0.0)
        
        # Filter past amounts in this category
        cat_amounts = [t["amount"] for t in history if t.get("category") == category]
        
        if len(cat_amounts) < 5:
            # Baseline check - single transaction > $1000 is always highlighted
            if amount > 1000.0:
                return True, f"Anomalous transaction: High amount of ${amount:.2f} (exceeds $1000 standard review threshold)."
            return False, "Insufficient history for statistical detection."
            
        mean = np.mean(cat_amounts)
        std = np.std(cat_amounts)
        
        if std == 0:
            std = 1.0
            
        z_score = (amount - mean) / std
        
        if z_score > 3.0:
            return True, f"High statistical anomaly detected (Z-Score: {z_score:.2f}). Transaction amount of ${amount:.2f} is significantly higher than your average {category} spend of ${mean:.2f}."
        
        return False, "Normal spend pattern."
