# AI-Powered Virtual Personal Finance Assistant: Technical Specification Document

This document defines the complete architecture, database design, API specifications, AI/ML design, and deployment roadmap for the Personal Finance Assistant system.

---

## 1. System Architecture

### 1.1 High-Level Architecture Diagram
The system follows a modern decoupled architecture where the Frontend client interacts with microservices through an API Gateway, and AI models process transactions asynchronously.

```mermaid
graph TD
    Client[Web & Mobile Clients] <-->|HTTPS / WebSockets| APIGateway[API Gateway / Envoy]
    APIGateway <--> AuthSvc[Authentication Service]
    APIGateway <--> TransactionSvc[Transaction Sync Service]
    APIGateway <--> BudgetSvc[Budgeting & Savings Service]
    APIGateway <--> ChatbotSvc[AI Chatbot Service]
    APIGateway <--> ReportSvc[Reporting & PDF Service]

    TransactionSvc -->|Publish Transaction Events| MessageBroker[RabbitMQ / Kafka]
    MessageBroker -->|Consume Transactions| MLCategorizer[ML Categorization Worker]
    MessageBroker -->|Consume Events| AnomalyDetector[Anomaly & Fraud Service]

    %% Databases
    AuthSvc --> UserDB[(PostgreSQL - Users & MFA)]
    TransactionSvc --> TxDB[(PostgreSQL - Transactions)]
    BudgetSvc --> BudgetDB[(PostgreSQL - Budgets)]
    ChatbotSvc --> VectorDB[(PGVector / Pinecone - RAG KB)]
    ChatbotSvc --> Cache[(Redis Cache)]
    MLCategorizer --> TxDB
```

### 1.2 Low-Level Architecture Diagram
This diagram highlights internal class components, dependency injections, and data access layers.

```mermaid
graph LR
    subgraph FastAPI Backend App
        Router[API Routers] --> Controllers[Controllers]
        Controllers --> Services[Business Logic Services]
        Services --> Repositories[Data Access Repositories]
        Services --> MLRunner[ML Engine Runner]
        Repositories --> Database[(Database Connection Pool)]
        MLRunner --> ModelLoader[Model Loader & Inference]
    end
    subgraph Client Application
        UI[UI View Components] --> State[State Store / Redux]
        State --> ApiClient[API Client Axios]
    end
    ApiClient <--> Router
```

### 1.3 Component Diagram
A view of service interactions, packages, and library dependencies.

```mermaid
graph TD
    subgraph Backend Services
        direction TB
        Main[FastAPI Web Core]
        AuthModule[Passlib / Jose Auth Module]
        MLModule[Scikit-Learn / Pandas Inference Engine]
        ChatModule[RAG Knowledge Store & Query]
        SyncModule[Plaid Mock Client / Sync Handler]
    end
    Main --> AuthModule
    Main --> MLModule
    Main --> ChatModule
    Main --> SyncModule
```

### 1.4 Deployment Diagram
Enterprise deployment target on AWS using Elastic Kubernetes Service (EKS), Route 53, ALB, and secure RDS instances.

```mermaid
graph TD
    User([User Client]) -->|DNS Query| Route53[Amazon Route 53]
    User -->|HTTPS| ALB[Application Load Balancer]
    subgraph AWS VPC
        subgraph Public Subnets
            ALB
        end
        subgraph Private Subnets
            subgraph EKS Cluster
                Ingress[Nginx Ingress Controller] --> Pods[FastAPI Backend Pods]
                Pods --> RedisPod[Redis Cache Pod]
            end
            RDS[(Amazon Aurora PostgreSQL Multi-AZ)]
            S3[(Amazon S3 - PDF/CSV Exports)]
        end
    end
    ALB --> Ingress
    Pods --> RDS
    Pods --> S3
```

### 1.5 Data Flow Diagram (DFD - Level 1)
Shows how financial data flows from bank integration, processes through ML models, and stores for reporting and chat insights.

```mermaid
graph TD
    BankAPI[Bank Open Banking API] -->|Raw Transaction Feed| SyncSvc[Sync Service]
    SyncSvc -->|Write Raw Tx| DB[(PostgreSQL)]
    SyncSvc -->|Raw Payload| MLEngine[ML Categorization Model]
    MLEngine -->|Vector/Tag output| CleanTx[Categorized Transaction Store]
    CleanTx --> DB
    DB -->|Aggregated Data| ReportingEngine[Reporting Engine]
    DB -->|Transaction History| ChatbotRAG[Chatbot RAG Vector Search]
    ReportingEngine -->|PDF / Excel Sheet| UserDownload[User Report Downloads]
```

### 1.6 Microservices Architecture
- **API Gateway**: Handles SSL termination, routing, rate limiting, and global authentication checks.
- **Identity & Access Management (IAM)**: Exposes token validation endpoints.
- **Transaction & Sync Microservice**: Links with Plaid or Open Banking aggregators.
- **Budgeting Engine**: Evaluates current spend vs. limit alerts.
- **AI/ML Engine (Asynchronous worker)**: Re-scores transactions and forecasts trends.
- **Notification Microservice**: Broadcasts pushes, SMS, and emails.

### 1.7 API Gateway Design
- **Technologies**: Kong, Apigee, or AWS API Gateway.
- **Key Policies**:
  - **Rate Limiting**: 100 requests per minute per authenticated client IP.
  - **CORS Policies**: Explicit origin mapping matching client domains.
  - **Token Validation**: JSON Web Token (JWT) verification on incoming headers (`Authorization: Bearer <JWT_TOKEN>`).

---

## 2. Technology Stack Recommendation

| Layer | Recommended Technologies | Justification |
| :--- | :--- | :--- |
| **Frontend** | React, Next.js, Tailwind CSS, TypeScript, Chart.js / Lucide icons | Fast server-side rendering (SSR), strict types, robust UI drawing APIs, responsive custom designs. |
| **Backend** | Python, FastAPI, Uvicorn, SQLAlchemy / Pydantic | High performance, native async support, fast documentation generation, and seamless integration with ML libraries. |
| **Database** | PostgreSQL, Redis, PgVector | Solid ACID compatibility, fast session caches, native similarity searches for RAG text queries. |
| **AI / ML** | Scikit-Learn, Pandas, NumPy, SentenceTransformers, OpenAI API | Industry standard toolset for TF-IDF classifications, timeseries forecasting, and advanced language embeddings. |
| **Security** | Auth0 / JWT, passlib (bcrypt), PyOTP (MFA) | Modern cryptographic hashing, OAuth 2.0 authorization, and secure standard MFA configurations. |
| **DevOps** | Docker, Kubernetes, Prometheus, Grafana | Lightweight reproducible container structures, horizontal pod autoscaling, detailed visual dashboard metrics. |

---

## 3. Database Design

### 3.1 Entity Relationship Diagram (ERD)
The schema maps financial tracking, user accounts, and AI integrations.

```mermaid
erDiagram
    USERS ||--o{ BANK_ACCOUNTS : "owns"
    USERS ||--o{ BUDGETS : "defines"
    USERS ||--o{ SAVINGS_GOALS : "tracks"
    USERS ||--o{ CHAT_HISTORY : "sends"
    USERS ||--o{ NOTIFICATIONS : "receives"
    USERS ||--o{ REPORTS : "requests"
    
    BANK_ACCOUNTS ||--o{ TRANSACTIONS : "contains"
    TRANSACTIONS ||--o{ AI_INSIGHTS : "triggers"
```

### 3.2 Detailed Database Schema Definitions

#### Users Table (`users`)
Holds administrative and credential details.
- `id` (UUID, Primary Key): Unique user identifier.
- `email` (VARCHAR(150), Unique, Indexed): Email login address.
- `password_hash` (VARCHAR(256)): Bcrypt hashed password.
- `full_name` (VARCHAR(100)): User's name.
- `role` (VARCHAR(20), Default 'user'): Role for access control ('user', 'admin').
- `is_mfa_enabled` (BOOLEAN, Default FALSE): Multi-factor authentication flag.
- `mfa_secret` (VARCHAR(100), Nullable): Base32 secret for TOTP.
- `created_at` (TIMESTAMP): Creation date.

#### Bank Accounts Table (`bank_accounts`)
Linked bank account references.
- `id` (UUID, Primary Key): Account identifier.
- `user_id` (UUID, Foreign Key referencing `users.id`): Owner account.
- `institution_name` (VARCHAR(100)): Name of the linked bank (e.g. Chase, Mock Bank).
- `account_name` (VARCHAR(100)): Specific account name (e.g. Checking Account).
- `account_type` (VARCHAR(50)): Checking, Savings, Credit Card, Investment.
- `balance` (DECIMAL(12, 2)): Current balance.
- `currency` (VARCHAR(3), Default 'USD'): Account currency.
- `linked_at` (TIMESTAMP): Linking timestamp.

#### Transactions Table (`transactions`)
List of synced financial entries.
- `id` (UUID, Primary Key): Transaction identifier.
- `account_id` (UUID, Foreign Key referencing `bank_accounts.id`): Associated bank account.
- `amount` (DECIMAL(12, 2)): Positive for debit, negative for credit/refunds.
- `merchant_name` (VARCHAR(150)): Merchant name.
- `category` (VARCHAR(100)): Categorization tag (e.g. Food, Utilities, Shopping).
- `is_ai_categorized` (BOOLEAN, Default FALSE): If categorized by ML model.
- `transaction_date` (DATE): Date transaction occurred.
- `synced_at` (TIMESTAMP): Date records imported into database.

#### Budgets Table (`budgets`)
Defined spending limits.
- `id` (UUID, Primary Key): Budget identifier.
- `user_id` (UUID, Foreign Key referencing `users.id`): Associated owner.
- `category` (VARCHAR(100)): Category budget restriction (e.g. Food, Entertainment) or 'all' for overall budget.
- `amount_limit` (DECIMAL(12, 2)): Budget cap.
- `current_spend` (DECIMAL(12, 2)): Dynamically computed spending.
- `start_date` (DATE): Start date.
- `end_date` (DATE): End date.

#### Savings Goals Table (`savings_goals`)
Targets for saving funds.
- `id` (UUID, Primary Key): Goal identifier.
- `user_id` (UUID, Foreign Key referencing `users.id`): Target owner.
- `goal_name` (VARCHAR(100)): E.g., Emergency Fund, Vacation.
- `target_amount` (DECIMAL(12, 2)): Financial target.
- `current_amount` (DECIMAL(12, 2)): Money allocated.
- `target_date` (DATE): Target date.
- `created_at` (TIMESTAMP): Creation timestamp.

#### AI Insights Table (`ai_insights`)
Personalized saving alerts and anomalies.
- `id` (UUID, Primary Key): Insight identifier.
- `user_id` (UUID, Foreign Key referencing `users.id`): Targeting.
- `title` (VARCHAR(200)): Headline.
- `description` (TEXT): Insight text.
- `insight_type` (VARCHAR(50)): Category (e.g., 'saving_opportunity', 'budget_risk', 'fraud_alert').
- `created_at` (TIMESTAMP): Generation date.

#### Chat History Table (`chat_history`)
Conversations with the chatbot.
- `id` (UUID, Primary Key): Message identifier.
- `user_id` (UUID, Foreign Key referencing `users.id`): User in the chat.
- `sender` (VARCHAR(10)): 'user' or 'ai'.
- `message` (TEXT): Text payload.
- `timestamp` (TIMESTAMP): Sent time.

#### Notifications Table (`notifications`)
User warnings and milestones.
- `id` (UUID, Primary Key): Notification identifier.
- `user_id` (UUID, Foreign Key referencing `users.id`): Target.
- `title` (VARCHAR(150)): Title.
- `message` (TEXT): Message detail.
- `is_read` (BOOLEAN, Default FALSE): Read flag.
- `created_at` (TIMESTAMP): Broadcast timestamp.

#### Reports Table (`reports`)
Metadata for generated financial exports.
- `id` (UUID, Primary Key): Report ID.
- `user_id` (UUID, Foreign Key referencing `users.id`): Recipient.
- `report_type` (VARCHAR(20)): 'weekly', 'monthly'.
- `start_date` (DATE): Report coverage start.
- `end_date` (DATE): Report coverage end.
- `file_path` (VARCHAR(256)): Path to generated PDF/Excel in storage.
- `created_at` (TIMESTAMP): Creation date.

---

## 4. User Roles & Permissions (RBAC)

The system enforces strict Role-Based Access Control (RBAC) checked via JWT claims.

| Resource / Action | End User | System Admin |
| :--- | :---: | :---: |
| Link Bank Account | ✔ | ✖ |
| View own Reports & Insights | ✔ | ✖ |
| Update own Budgets & Goals | ✔ | ✖ |
| Access Chatbot | ✔ | ✖ |
| View System Logs | ✖ | ✔ |
| Manage All User Accounts | ✖ | ✔ |
| Override ML Rules Globally | ✖ | ✔ |
| Monitor System Health & API Metrics | ✖ | ✔ |

---

## 5. UI/UX Wireframe & Design System

### 5.1 Design Tokens
- **Theme**: Dark mode priority, using a glassmorphic aesthetic.
- **Palette**:
  - Background: Deep slate/dark space (`#0f172a`, `#1e293b`).
  - Cards: Translucent dark grey (`rgba(30, 41, 59, 0.7)`) with fine borders (`border: 1px solid rgba(255, 255, 255, 0.1)`).
  - Accent color: Emerald Green (`#10b981`) for savings/success, Electric blue (`#3b82f6`) for information, Crimson (`#ef4444`) for budget overruns/warnings.
- **Typography**: Inter / Outfit fonts. Smooth gradients on headings.
- **Micro-animations**: Button shifts on hover, glowing cards, sliding chat panel drawers.

---

## 6. Functional Modules Specification

1. **User Authentication**: Signed tokens utilizing secure JWTs. Multi-Factor (MFA) enabled via TOTP apps (Google Authenticator).
2. **Banking Integration**: Sync endpoints simulating Plaid token exchanges. Returns mock transaction fields.
3. **Expense Analysis**: Automatically groups transactions into standard buckets (Food, Rent, Shopping, Entertainment, Bills).
4. **Budget Management**: Active checking of expenses against budget ranges. Sends notification alerts if thresholds (>80%) are exceeded.
5. **Savings Recommendations**: Predictive engine analyzing savings rate to suggest timeline feasibility.
6. **AI Chatbot**: Real-time context parsing. Can execute local mathematical queries on the user's spending data.
7. **Reporting**: Asynchronously generates PDF/Excel document links.
8. **Notifications**: Immediate toast alerts for user interaction.

---

## 7. Machine Learning Features Design

### 7.1 Expense Categorization Model
- **Model Type**: TF-IDF (Term Frequency-Inverse Document Frequency) vectorization + Multinomial Naive Bayes / Logistic Regression.
- **Dataset Requirements**: 100,000 labeled transaction descriptions mapped to standard categories.
- **Features**: Raw transaction merchant text, transaction amount, day of the week, account type.
- **Training Pipeline**: Preprocess text (lowercase, remove special characters), vectorize using TF-IDF, split data (80/20 train/test), fit model, export pickle artifacts.
- **Evaluation Metrics**: F1-Score (>0.92 targeted), Accuracy, Confusion Matrix.
- **Deployment Strategy**: Serialized ML pipeline loaded into memory on server start for immediate execution.

### 7.2 Budget Prediction
- **Model Type**: Time-Series Autoregressive Integrated Moving Average (ARIMA) / Facebook Prophet / Linear Regression on monthly buckets.
- **Features**: Past 12-month categorical spends, monthly inflation index, seasonal calendar multipliers.
- **Metrics**: Mean Absolute Percentage Error (MAPE < 8%).

### 7.3 Savings Recommendation Engine
- **Strategy**: Rule-based decision forest using financial heuristics (e.g., 50/30/20 budget allocations) cross-referenced with active spending habits.

### 7.4 Financial Health Score
- **Inputs**: Savings Rate, Debt-to-Income, Budget adherence, Anomaly frequency.
- **Output**: Multi-factor scoring range from 0 (Critical) to 100 (Optimal).

### 7.5 Fraud Detection
- **Model Type**: Isolation Forest (Anomaly Detection).
- **Features**: Distance from average category spend, geo-location hops (mocked), high-velocity transaction frequency.

---

## 8. Chatbot & RAG Architecture

```mermaid
graph TD
    UserQuery[User Query: How much did I spend on Food?] --> NLP[NLP Intent Parser]
    NLP --> ContextManager[Context Manager]
    ContextManager --> DatabaseQuery[Database SQL Query Constructor]
    ContextManager --> RAGSearch[Vector Search on Finance Knowledge Base]
    DatabaseQuery --> DB[(Transactions DB)]
    RAGSearch --> VectorDB[(Pinecone/PgVector)]
    DB --> Merger[Response Merger]
    VectorDB --> Merger
    Merger --> LLM[LLM / Response Template Generator]
    LLM --> FinalResponse[Response: You spent $420 this month.]
```

### 8.1 NLP Pipeline
1. **Tokenization & NER (Named Entity Recognition)**: Extract merchants, dates (e.g., "last week"), amounts, and category terms.
2. **Intent Parsing**: Identify requests like `get_spend_summary`, `get_savings_advice`, or `general_qa`.
3. **Context Retention**: Maintain the last 5 user prompts to answer relative follow-up queries (e.g., "And what about shopping?").
4. **RAG Knowledge Base**: A vector DB containing text nodes from corporate savings guidelines, tax deductions, and budget rules.

---

## 9. API Design (REST API Specifications)

### 9.1 Authentication & User APIs

#### `POST /api/auth/register`
- **Request**:
  ```json
  {
    "email": "user@example.com",
    "password": "SecurePassword123!",
    "full_name": "John Doe"
  }
  ```
- **Response** (Status 201 Created):
  ```json
  {
    "id": "e8a49c67-6a1a-4d43-85f2-9ad282531aa1",
    "email": "user@example.com",
    "full_name": "John Doe",
    "mfa_qr_setup": "data:image/png;base64,...",
    "mfa_secret": "JBSWY3DPEHPK3PXP"
  }
  ```

#### `POST /api/auth/login`
- **Request**:
  ```json
  {
    "email": "user@example.com",
    "password": "SecurePassword123!",
    "otp_code": "123456"
  }
  ```
- **Response** (Status 200 OK):
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1Ni...",
    "token_type": "bearer"
  }
  ```

---

### 9.2 Banking & Transaction APIs

#### `POST /api/bank/link`
- **Request**:
  ```json
  {
    "public_token": "public-sandbox-1234-abcd",
    "institution_name": "Chase Bank"
  }
  ```
- **Response** (Status 200 OK):
  ```json
  {
    "status": "success",
    "message": "Account Chase Bank linked successfully.",
    "account_id": "a9019b7d-304b-4b2a-8bf8-192a95cbb201"
  }
  ```

#### `GET /api/transactions`
- **Headers**: `Authorization: Bearer <token>`
- **Response** (Status 200 OK):
  ```json
  [
    {
      "id": "t910a30b-d245-42a1-b845-e11a629fb8a9",
      "account_id": "a9019b7d-304b-4b2a-8bf8-192a95cbb201",
      "amount": 45.50,
      "merchant_name": "Whole Foods Market",
      "category": "Food",
      "is_ai_categorized": true,
      "transaction_date": "2026-06-12"
    }
  ]
  ```

#### `POST /api/transactions/categorize`
- **Request**:
  ```json
  {
    "transaction_id": "t910a30b-d245-42a1-b845-e11a629fb8a9",
    "custom_category": "Groceries"
  }
  ```
- **Response** (Status 200 OK):
  ```json
  {
    "id": "t910a30b-d245-42a1-b845-e11a629fb8a9",
    "category": "Groceries",
    "is_ai_categorized": false
  }
  ```

---

### 9.3 Budgeting & Savings APIs

#### `GET /api/budgets`
- **Response** (Status 200 OK):
  ```json
  [
    {
      "id": "b11a-d241...",
      "category": "Food",
      "amount_limit": 500.00,
      "current_spend": 320.45,
      "overspending_risk": "low"
    }
  ]
  ```

#### `POST /api/budgets`
- **Request**:
  ```json
  {
    "category": "Shopping",
    "amount_limit": 300.00
  }
  ```
- **Response** (Status 201 Created):
  ```json
  {
    "id": "b22a-c211...",
    "category": "Shopping",
    "amount_limit": 300.00
  }
  ```

#### `GET /api/savings`
- **Response** (Status 200 OK):
  ```json
  [
    {
      "id": "s801a...",
      "goal_name": "Vacation fund",
      "target_amount": 2000.00,
      "current_amount": 750.00,
      "estimated_completion_date": "2026-10-15"
    }
  ]
  ```

---

### 9.4 Chatbot & Reports APIs

#### `POST /api/chatbot/message`
- **Request**:
  ```json
  {
    "message": "Will I go over budget this month on groceries?"
  }
  ```
- **Response** (Status 200 OK):
  ```json
  {
    "response": "Based on your spending of $320.45 and remaining 15 days, we predict you will spend $480.00, which is within your limit of $500.00.",
    "insights_triggered": ["budget_limit_approaching"],
    "context": {
      "category": "Food",
      "current_spend": 320.45,
      "limit": 500.00
    }
  }
  ```

#### `GET /api/reports/download`
- **Parameters**: `format=pdf` (or `excel`), `report_type=monthly`
- **Response** (Status 200 OK):
  ```json
  {
    "download_url": "/api/static/downloads/report_june_2026.pdf",
    "status": "ready"
  }
  ```

---

## 10. Security Design

1. **AES-256 Encryption**: Encrypts linked bank tokens and account values at-rest in the Database.
2. **HTTPS / TLS 1.3**: Forces secure transmission protocols.
3. **MFA Protocol**: Leverages standard Google Authenticator TOTP tokens.
4. **Secrets Management**: AWS Secrets Manager/Vault holds banking APIs and JWT encryption keys.
5. **Regulatory Compliance**:
   - **GDPR**: User data erasure APIs ("Right to be forgotten") and export dumps.
   - **ISO/IEC 27001**: Implements zero-trust access, secure deployment logging, and regular pen-testing schedules.

---

## 11. Non-Functional Requirements

- **Performance**: Capable of resolving 5,000 requests/sec utilizing Redis cache and connection pool layers. Response latency < 2s.
- **Reliability**: Multi-Availability Zone RDS failover combined with autoscaling replica nodes.
- **Scalability**: Stateless backend pods enabling rapid dynamic horizontal scaling.

---

## 12. Testing Strategy

1. **Unit Testing**: PyTest for endpoints validation.
2. **Integration Testing**: Postman runner verification on core system user flows.
3. **Security Testing**: Bandit code analysis and manual JWT verification assessments.
4. **Performance Testing**: Locust benchmarks simulated at 5,000 virtual users.

---

## 13. Deployment Plan

### Docker Configuration (`Dockerfile`)
```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Kubernetes Service Manifest (`deployment.yaml`)
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: personal-finance-assistant
spec:
  replicas: 3
  selector:
    matchLabels:
      app: personal-finance
  template:
    metadata:
      labels:
        app: personal-finance
    spec:
      containers:
      - name: backend
        image: personal-finance-backend:latest
        ports:
        - containerPort: 8000
        envFrom:
        - secretRef:
            name: app-secrets
---
apiVersion: v1
kind: Service
metadata:
  name: personal-finance-svc
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 8000
  selector:
    app: personal-finance
```

---

## 14. Project Directory Structure

```
zoro/
├── backend/
│   ├── auth.py              # User authentication, hashing and role definitions
│   ├── chatbot.py           # NLP parser, prompt definitions, static knowledge RAG
│   ├── main.py              # API router, server init, file mounting
│   ├── ml_engine.py         # Category classification, regression forecasts, health score
│   └── requirements.txt     # Python requirements
├── frontend/
│   ├── app.js               # Application state, UI updates, canvas graphs
│   ├── index.html           # Core HTML skeleton (views & panels)
│   └── styles.css           # Premium styling & glassmorphism
├── documentation/
│   └── finance_assistant_specification.md  # Architectural layout details
├── run.ps1                  # Shell automation launcher
└── README.md                # General introduction
```

---

## 15. Project Timeline & Roadmap

1. **Phase 1: Architecture & Design Setup** (Weeks 1-2): ER Diagrams, API contracts alignment.
2. **Phase 2: Database & Core Service APIs** (Weeks 3-5): Authentication services, transaction store integrations.
3. **Phase 3: AI Models & Chatbot Pipeline** (Weeks 6-8): NLP chatbot, categorizations training, trends forecasting.
4. **Phase 4: Dashboard Frontend UI** (Weeks 9-11): Custom layouts, charts rendering, user drawers.
5. **Phase 5: E2E Integration, Auditing & Deployment** (Weeks 12-14): Testing, Dockerizations, AWS deployments.
