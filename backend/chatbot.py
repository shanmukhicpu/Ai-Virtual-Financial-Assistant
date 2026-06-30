import re
from typing import Dict, Any, List

# RAG Knowledge Base
KNOWLEDGE_BASE = [
    {
        "topic": "50/30/20 rule budgeting",
        "keywords": ["50/30/20", "budget rule", "how to budget", "split income"],
        "content": "The 50/30/20 rule is a simple budgeting guideline: allocate 50% of your net income to Needs (housing, utilities, groceries), 30% to Wants (dining out, shopping, hobbies), and 20% to Savings, investments, and debt reduction. This creates a balanced, sustainable financial lifestyle."
    },
    {
        "topic": "emergency fund size",
        "keywords": ["emergency fund", "savings buffer", "rainy day", "how much savings"],
        "content": "A standard emergency fund should cover 3 to 6 months of essential living expenses. Keep this money in a high-yield savings account (HYSA) so it remains liquid and easily accessible while still earning competitive interest."
    },
    {
        "topic": "debt payoff methods",
        "keywords": ["debt", "payoff", "avalanche", "snowball", "credit card debt"],
        "content": "Two major strategies exist: 1) The Debt Avalanche: pay off debts in order of highest interest rate first (saves the most money). 2) The Debt Snowball: pay off the smallest balances first (provides quick psychological wins to maintain momentum)."
    },
    {
        "topic": "investing guidelines",
        "keywords": ["investing", "stocks", "index funds", "etf", "grow money"],
        "content": "For long-term growth, low-cost broad-market index funds (tracking the S&P 500 or total stock market) are highly recommended. Always ensure you max out employer-matching 401(k) accounts first, as that represents an immediate 100% return on your money."
    },
    {
        "topic": "tax deductions",
        "keywords": ["tax", "deductions", "save tax", "401k", "ira"],
        "content": "You can reduce your taxable income by contributing to pre-tax retirement accounts like a traditional 401(k) or Traditional IRA. Health Savings Accounts (HSAs) offer a triple tax advantage: contributions are tax-deductible, growth is tax-free, and withdrawals for medical expenses are tax-free."
    }
]

class ChatbotManager:
    def __init__(self):
        pass

    def _query_rag_kb(self, message: str) -> str:
        """
        Simple keyword-matching similarity vector fallback to query the Knowledge Base.
        """
        msg_lower = message.lower()
        best_match = None
        highest_score = 0
        
        for doc in KNOWLEDGE_BASE:
            score = 0
            for kw in doc["keywords"]:
                if kw in msg_lower:
                    score += 3
            # check words overlap
            words = set(re.findall(r'\w+', msg_lower))
            doc_words = set(re.findall(r'\w+', doc["topic"].lower()))
            overlap = len(words.intersection(doc_words))
            score += overlap
            
            if score > highest_score and score >= 2:
                highest_score = score
                best_match = doc["content"]
                
        return best_match if best_match else "I couldn't find a direct match in our general finance knowledge base. However, as your personal assistant, I can analyze your transactions, check your budgets, or suggest savings methods!"

    def parse_user_intent_and_respond(self, message: str, db_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Processes intent and aggregates database values dynamically to return personalized context answers.
        """
        msg_lower = message.lower()
        response_text = ""
        insights = []
        
        # Pull DB contexts
        transactions = db_context.get("transactions", [])
        budgets = db_context.get("budgets", [])
        savings = db_context.get("savings", [])
        accounts = db_context.get("accounts", [])
        
        # Intent 1: Check account balance
        if any(w in msg_lower for w in ["balance", "how much money", "assets", "my accounts"]):
            if not accounts:
                response_text = "You haven't linked any bank accounts yet! Navigate to the Dashboard or Transactions tab to link a mock account."
            else:
                acc_details = []
                total = 0.0
                for a in accounts:
                    acc_details.append(f"{a['institution_name']} ({a['account_name']}): ${a['balance']:.2f}")
                    total += a['balance']
                response_text = f"Here are your currently linked accounts:\n" + "\n".join(acc_details) + f"\n\n**Total Net Worth:** ${total:.2f}"
                insights.append("balance_checked")
                
        # Intent 2: Budget status check
        elif any(w in msg_lower for w in ["budget", "spending limits", "how is my budget"]):
            if not budgets:
                response_text = "You don't have any budgets defined yet. Head to the Budget Planner tab to create one."
            else:
                lines = []
                for b in budgets:
                    pct = (b['current_spend'] / b['amount_limit']) * 100
                    lines.append(f"- **{b['category']}**: ${b['current_spend']:.2f} spent of ${b['amount_limit']:.2f} limit ({pct:.1f}%)")
                response_text = "Here is the status of your active category budgets:\n" + "\n".join(lines)
                insights.append("budget_checked")
                
        # Intent 3: Specific category query
        elif any(category.lower() in msg_lower for category in ["food", "shopping", "entertainment", "housing", "utilities"]):
            matched_category = None
            for cat in ["Food", "Shopping", "Entertainment", "Housing", "Gas & Utilities"]:
                if cat.lower() in msg_lower:
                    matched_category = cat
                    break
            
            # Sum recent amounts in category
            cat_txs = [t for t in transactions if t.get("category") == matched_category]
            total_cat_spend = sum(t["amount"] for t in cat_txs)
            
            # Find budget limit
            matching_budget = next((b for b in budgets if b["category"] == matched_category), None)
            
            if matched_category:
                response_text = f"You spent a total of **${total_cat_spend:.2f}** in the **{matched_category}** category across {len(cat_txs)} transactions."
                if matching_budget:
                    rem = matching_budget["amount_limit"] - total_cat_spend
                    if rem >= 0:
                        response_text += f" You have **${rem:.2f}** remaining in your monthly limit of ${matching_budget['amount_limit']:.2f}."
                    else:
                        response_text += f" WARNING: You are over budget by **${abs(rem):.2f}** (limit: ${matching_budget['amount_limit']:.2f})!"
                else:
                    response_text += " You do not have a budget limit configured for this category."
                insights.append("category_spend_checked")
                
        # Intent 4: Savings goal checklist
        elif any(w in msg_lower for w in ["savings", "savings goal", "vacation fund", "emergency fund"]):
            if not savings:
                response_text = "You don't have any active savings goals defined. Start tracking targets on the Savings Goals screen!"
            else:
                lines = []
                for s in savings:
                    pct = (s['current_amount'] / s['target_amount']) * 100
                    lines.append(f"- **{s['goal_name']}**: Saved ${s['current_amount']:.2f} / ${s['target_amount']:.2f} ({pct:.1f}%)")
                response_text = "Here are your current savings goals progress:\n" + "\n".join(lines)
                insights.append("savings_checked")
                
        # Intent 5: Fallback to General RAG Knowledge Base
        else:
            response_text = self._query_rag_kb(message)
            insights.append("rag_kb_query")
            
        return {
            "response": response_text,
            "insights_triggered": insights
        }
