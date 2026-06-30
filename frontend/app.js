// App State Management
let currentUser = null;
let activeView = "landing";
let activeTab = "dashboard";
let charts = {}; // references to Chart.js instances

// Global API Request Helper
async function apiRequest(endpoint, options = {}) {
    const token = localStorage.getItem("jwt_token");
    const headers = {
        "Content-Type": "application/json",
        ...(options.headers || {})
    };
    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }
    
    try {
        const response = await fetch(endpoint, { ...options, headers });
        
        if (response.status === 401 && endpoint !== "/api/auth/login") {
            localStorage.removeItem("jwt_token");
            switchView("auth", "login");
            showToast("Session expired. Please log in again.", "warning");
            throw new Error("Unauthorized");
        }
        
        if (!response.ok) {
            const err = await response.json().catch(() => ({}));
            throw new Error(err.detail || "Request failed");
        }
        
        // Check for CSV download or binary streams
        const contentType = response.headers.get("content-type");
        if (contentType && contentType.includes("text/csv")) {
            return response;
        }
        
        return await response.json();
    } catch (error) {
        console.error(`API Error on ${endpoint}:`, error);
        throw error;
    }
}

// Global Toast System
function showToast(message, type = "info") {
    const container = document.getElementById("toast-container");
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    
    let icon = "ℹ️";
    if (type === "success") icon = "✅";
    if (type === "warning") icon = "⚠️";
    if (type === "danger") icon = "🚨";
    
    toast.innerHTML = `<span>${icon}</span> <div>${message}</div>`;
    container.appendChild(toast);
    
    // Auto-remove after 4 seconds
    setTimeout(() => {
        toast.style.animation = "fadeIn 0.3s ease reverse";
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// Switch between Primary Views: 'landing', 'auth', 'app'
function switchView(viewName, subType = "") {
    document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
    activeView = viewName;
    
    if (viewName === "landing") {
        document.getElementById("landing-view").classList.add("active");
    } else if (viewName === "auth") {
        document.getElementById("auth-view").classList.add("active");
        if (subType === "register") {
            toggleAuthForm("register");
        } else {
            toggleAuthForm("login");
        }
    } else if (viewName === "app") {
        document.getElementById("app-view").classList.add("active");
        loadAppWorkspace();
    }
}

// Toggle Auth Forms (Login vs Register vs MFA)
function toggleAuthForm(formType) {
    const registerForm = document.getElementById("register-form");
    const loginForm = document.getElementById("login-form");
    const mfaSetup = document.getElementById("mfa-setup-panel");
    const authTitle = document.getElementById("auth-title");
    const authSubtitle = document.getElementById("auth-subtitle");
    
    registerForm.classList.add("hidden");
    loginForm.classList.add("hidden");
    mfaSetup.classList.add("hidden");
    
    if (formType === "register") {
        registerForm.classList.remove("hidden");
        authTitle.innerText = "Create FinanceAI Profile";
        authSubtitle.innerText = "Experience intelligent expense management";
    } else if (formType === "login") {
        loginForm.classList.remove("hidden");
        authTitle.innerText = "Access Your Dashboard";
        authSubtitle.innerText = "Login using standard credentials";
    } else if (formType === "mfa-setup") {
        mfaSetup.classList.remove("hidden");
        authTitle.innerText = "Setup Identity MFA";
        authSubtitle.innerText = "Scan details below into your authenticator app";
    }
}

// ----------------- USER AUTHENTICATIONS -----------------

async function handleRegister(event) {
    event.preventDefault();
    const name = document.getElementById("reg-name").value;
    const email = document.getElementById("reg-email").value;
    const password = document.getElementById("reg-password").value;
    
    try {
        const data = await apiRequest("/api/auth/register", {
            method: "POST",
            body: JSON.stringify({ email, password, full_name: name })
        });
        
        showToast("Registration successful. Setting up MFA.", "success");
        
        // Show MFA Setup Screen
        toggleAuthForm("mfa-setup");
        document.getElementById("mfa-secret-key").innerText = data.mfa_secret;
        
        // Simulate drawing a QR Code image on screen
        const qrCanvas = document.getElementById("mfa-qr-canvas");
        qrCanvas.innerHTML = `<div style="padding:10px; font-size:11px; font-weight:bold; color:#0f172a;">FinanceAI MFA<br>Secret: ${data.mfa_secret}</div>`;
        
    } catch (err) {
        showToast(err.message, "danger");
    }
}

function completeMfaSetup() {
    toggleAuthForm("login");
    showToast("MFA configured. Enter code during credentials verification.", "info");
}

async function handleLogin(event) {
    event.preventDefault();
    const email = document.getElementById("login-email").value;
    const password = document.getElementById("login-password").value;
    const otpCode = document.getElementById("login-otp").value;
    
    try {
        const data = await apiRequest("/api/auth/login", {
            method: "POST",
            body: JSON.stringify({ email, password, otp_code: otpCode })
        });
        
        localStorage.setItem("jwt_token", data.access_token);
        showToast("Welcome to FinanceAI!", "success");
        switchView("app");
    } catch (err) {
        showToast(err.message, "danger");
    }
}

function handleLogout() {
    localStorage.removeItem("jwt_token");
    currentUser = null;
    switchView("landing");
    showToast("Logged out of session.", "info");
}

// ----------------- APP SYSTEM WORKSPACE -----------------

async function loadAppWorkspace() {
    try {
        currentUser = await apiRequest("/api/auth/me");
        
        // Set User details in sidebar
        document.getElementById("sidebar-user-name").innerText = currentUser.full_name;
        document.getElementById("sidebar-user-role").innerText = currentUser.role === "admin" ? "System Administrator" : "Premium Member";
        
        // Reveal Admin Tab if roles match
        const adminBtn = document.getElementById("nav-admin-btn");
        if (currentUser.role === "admin") {
            adminBtn.classList.remove("hidden");
        } else {
            adminBtn.classList.add("hidden");
        }
        
        // Navigate to active tab
        switchTab(activeTab);
    } catch (err) {
        switchView("landing");
    }
}

// Tab panel switches
function switchTab(tabId) {
    activeTab = tabId;
    
    // Update active nav button styling
    document.querySelectorAll(".sidebar-menu .menu-item").forEach(btn => {
        btn.classList.remove("active");
    });
    
    // Find active navigation menu item
    const matchBtn = Array.from(document.querySelectorAll(".sidebar-menu .menu-item")).find(b => b.outerHTML.includes(tabId));
    if (matchBtn) matchBtn.classList.add("active");
    
    // Reveal target tab layout panel
    document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
    document.getElementById(`${tabId}-tab`).classList.add("active");
    
    // Update Page title
    const formattedTitle = tabId.charAt(0).toUpperCase() + tabId.slice(1);
    document.getElementById("current-tab-title").innerText = formattedTitle === "Budgets" ? "Budget Planner" : formattedTitle;
    
    // Fetch tab-specific endpoints
    refreshTabData(tabId);
}

// Refresh data context based on current tab state
async function refreshTabData(tabId) {
    if (tabId === "dashboard") {
        await loadDashboard();
    } else if (tabId === "transactions") {
        await loadTransactions();
    } else if (tabId === "budgets") {
        await loadBudgets();
    } else if (tabId === "savings") {
        await loadSavings();
    } else if (tabId === "reports") {
        await loadReports();
    } else if (tabId === "settings") {
        await loadSettings();
    } else if (tabId === "admin") {
        await loadAdminMetrics();
    }
}

// ----------------- TAB WORKSPACES -----------------

// TAB 1: DASHBOARD
async function loadDashboard() {
    try {
        const txs = await apiRequest("/api/transactions");
        const budgets = await apiRequest("/api/budgets");
        const reportsSummary = await apiRequest("/api/reports/summary");
        
        // Sum balances
        let checkingSum = 4820.50; // Mock checking default
        let savingsSum = 12500.00; // Mock savings default
        
        document.getElementById("dash-checking-balance").innerText = `$${checkingSum.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
        document.getElementById("dash-savings-balance").innerText = `$${savingsSum.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
        document.getElementById("dash-spend-balance").innerText = `$${reportsSummary.current_month_spend.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
        document.getElementById("dash-health-score").innerText = `${reportsSummary.health_score}/100`;
        
        // Load recent transaction rows (max 5)
        const tbody = document.getElementById("dash-transactions-body");
        tbody.innerHTML = "";
        txs.slice(0, 5).forEach(t => {
            const row = document.createElement("tr");
            row.innerHTML = `
                <td><strong>${t.merchant_name}</strong></td>
                <td><span class="badge-tag ${t.category.toLowerCase().replace(" & ", "-")}">${t.category}</span></td>
                <td class="bold">$${t.amount.toFixed(2)}</td>
                <td>${t.transaction_date}</td>
            `;
            tbody.appendChild(row);
        });
        
        // Redraw category doughnut chart
        renderCategoryDoughnutChart(txs);
        
        // Update notification count triggers based on overrun anomalies
        const overrunCount = budgets.filter(b => b.current_spend > b.amount_limit).length;
        const anomaliesCount = reportsSummary.anomalies_detected.length;
        const totalAlerts = overrunCount + anomaliesCount;
        
        const badge = document.getElementById("notif-badge");
        if (totalAlerts > 0) {
            badge.innerText = totalAlerts;
            badge.classList.remove("hidden");
            
            // Populate notif dropdown list
            const notifList = document.getElementById("notif-list");
            notifList.innerHTML = "";
            
            budgets.forEach(b => {
                if (b.current_spend > b.amount_limit) {
                    const div = document.createElement("div");
                    div.className = "notif-item";
                    div.innerHTML = `<span class="title">⚠️ Budget Overrun</span> <p>You have exceeded your ${b.category} limit by $${(b.current_spend - b.amount_limit).toFixed(2)}</p>`;
                    notifList.appendChild(div);
                }
            });
            
            reportsSummary.anomalies_detected.forEach(anom => {
                const div = document.createElement("div");
                div.className = "notif-item";
                div.innerHTML = `<span class="title">🚨 Spend Anomaly</span> <p>${anom.merchant_name}: $${anom.amount.toFixed(2)} flagged as abnormal activity.</p>`;
                notifList.appendChild(div);
            });
        } else {
            badge.classList.add("hidden");
        }
        
    } catch (err) {
        showToast("Error updating dashboard values.", "danger");
    }
}

// Chart.js Category render
function renderCategoryDoughnutChart(transactions) {
    const ctx = document.getElementById("categoryChart").getContext("2d");
    
    // Group transaction aggregates
    const sums = {};
    transactions.forEach(t => {
        sums[t.category] = (sums[t.category] || 0) + t.amount;
    });
    
    const labels = Object.keys(sums);
    const data = Object.values(sums);
    
    if (charts["category"]) {
        charts["category"].destroy();
    }
    
    charts["category"] = new Chart(ctx, {
        type: "doughnut",
        data: {
            labels,
            datasets: [{
                data,
                backgroundColor: ["#10b981", "#3b82f6", "#8b5cf6", "#f57c00", "#ef4444", "#94a3b8"],
                borderWidth: 1,
                borderColor: "rgba(15, 23, 42, 0.65)"
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: "right",
                    labels: {
                        color: "#94a3b8",
                        font: { family: "Inter", size: 11 }
                    }
                }
            }
        }
    });
}

// TAB 2: TRANSACTIONS
async function loadTransactions() {
    try {
        const txs = await apiRequest("/api/transactions");
        const tbody = document.getElementById("tx-table-body");
        tbody.innerHTML = "";
        
        txs.forEach(t => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td><strong>${t.merchant_name}</strong></td>
                <td>${t.transaction_date}</td>
                <td>
                    <select class="table-category-select" onchange="changeTxCategory('${t.id}', this.value)">
                        <option value="Food" ${t.category === "Food" ? "selected" : ""}>Food</option>
                        <option value="Shopping" ${t.category === "Shopping" ? "selected" : ""}>Shopping</option>
                        <option value="Entertainment" ${t.category === "Entertainment" ? "selected" : ""}>Entertainment</option>
                        <option value="Gas & Utilities" ${t.category === "Gas & Utilities" ? "selected" : ""}>Gas & Utilities</option>
                        <option value="Housing" ${t.category === "Housing" ? "selected" : ""}>Housing</option>
                        <option value="Health & Wellness" ${t.category === "Health & Wellness" ? "selected" : ""}>Health & Wellness</option>
                        <option value="Miscellaneous" ${t.category === "Miscellaneous" ? "selected" : ""}>Miscellaneous</option>
                    </select>
                </td>
                <td class="bold">$${t.amount.toFixed(2)}</td>
                <td>
                    <span class="badge-status ${t.is_ai_categorized ? 'ai' : ''}">
                        ${t.is_ai_categorized ? '🤖 ML Predicted' : '👤 User Manual'}
                    </span>
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (err) {
        showToast("Error retrieving transaction history.", "danger");
    }
}

async function changeTxCategory(txId, newCategory) {
    try {
        await apiRequest("/api/transactions/categorize", {
            method: "POST",
            body: JSON.stringify({ transaction_id: txId, category: newCategory })
        });
        showToast("Transaction category updated.", "success");
        // refresh data aggregates
        refreshTabData(activeTab);
    } catch (err) {
        showToast(err.message, "danger");
    }
}

async function testMLCategorization() {
    const merchant = document.getElementById("ml-merchant-input").value;
    if (!merchant) return;
    
    try {
        const res = await apiRequest(`/api/transactions/trigger-ml-categorization?merchant_name=${encodeURIComponent(merchant)}`, {
            method: "POST"
        });
        
        document.getElementById("ml-prediction-result").innerHTML = 
            `💡 Prediction: <strong>${res.predicted_category}</strong> <span style="font-size:10px; color:#94a3b8;">(${res.engine})</span>`;
    } catch (err) {
        showToast(err.message, "danger");
    }
}

// TAB 3: BUDGETS
async function loadBudgets() {
    try {
        const budgets = await apiRequest("/api/budgets");
        const container = document.getElementById("budget-progress-list");
        container.innerHTML = "";
        
        if (budgets.length === 0) {
            container.innerHTML = `<div class="empty-state">No budgets created yet. Adjust limit on the right panel.</div>`;
            return;
        }
        
        budgets.forEach(b => {
            const pct = (b.current_spend / b.amount_limit) * 100;
            let statusClass = "";
            if (pct >= 100) statusClass = "danger";
            else if (pct >= 80) statusClass = "warning";
            
            const div = document.createElement("div");
            div.className = "budget-progress-item";
            div.innerHTML = `
                <div class="budget-progress-header">
                    <span><strong>${b.category}</strong></span>
                    <span class="spend-stats">$${b.current_spend.toFixed(2)} spent of $${b.amount_limit.toFixed(2)}</span>
                </div>
                <div class="progress-bar-container">
                    <div class="progress-bar-fill ${statusClass}" style="width: ${Math.min(100, pct)}%"></div>
                </div>
                <p style="font-size: 11px; color: var(--color-text-dim); margin-top: 5px;">
                    ${pct >= 100 ? '🔴 Budget overrun alert! Action required.' : pct >= 80 ? '🟡 Limit threshold warning (>80%)' : '🟢 Within healthy bounds'}
                </p>
            `;
            container.appendChild(div);
        });
    } catch (err) {
        showToast("Error retrieving budget planner data.", "danger");
    }
}

async function handleCreateBudget(event) {
    event.preventDefault();
    const category = document.getElementById("budget-category-select").value;
    const limit = parseFloat(document.getElementById("budget-limit-input").value);
    
    try {
        await apiRequest("/api/budgets", {
            method: "POST",
            body: JSON.stringify({ category, amount_limit: limit })
        });
        showToast("Budget defined successfully.", "success");
        refreshTabData(activeTab);
    } catch (err) {
        showToast(err.message, "danger");
    }
}

// TAB 4: SAVINGS GOALS
async function loadSavings() {
    try {
        const savings = await apiRequest("/api/savings");
        const listContainer = document.getElementById("savings-goals-list");
        listContainer.innerHTML = "";
        
        if (savings.length === 0) {
            listContainer.innerHTML = `<div class="empty-state">No savings goal set.</div>`;
            return;
        }
        
        savings.forEach(s => {
            const pct = Math.round((s.current_amount / s.target_amount) * 100);
            
            // SVG circular stroke dasharray math (Radius: 45, Perimeter ~ 283)
            const circumference = 2 * Math.PI * 40;
            const strokeDash = (Math.min(100, pct) / 100) * circumference;
            
            const div = document.createElement("div");
            div.className = "savings-goal-card glass-card";
            div.innerHTML = `
                <h4>${s.goal_name}</h4>
                <div class="goal-ring-wrapper">
                    <svg viewBox="0 0 100 100" class="circular-chart">
                        <circle class="circle-bg" cx="50" cy="50" r="40"></circle>
                        <circle class="circle-fill" cx="50" cy="50" r="40" 
                            stroke-dasharray="${strokeDash} ${circumference}"
                        ></circle>
                    </svg>
                    <div class="percentage">${pct}%</div>
                </div>
                <div class="goal-stats">
                    <span class="bold">$${s.current_amount.toLocaleString()}</span> saved of $${s.target_amount.toLocaleString()}<br>
                    <span style="font-size:11px;">Target: ${s.target_date}</span>
                </div>
                <button class="btn btn-outline btn-block text-xs" onclick="openSavingsAllocateModal('${s.id}', '${s.goal_name}')">➕ Allocate Funds</button>
            `;
            listContainer.appendChild(div);
        });
    } catch (err) {
        showToast("Error updating savings goal lists.", "danger");
    }
}

async function handleCreateSavingsGoal(event) {
    event.preventDefault();
    const goalName = document.getElementById("savings-name").value;
    const target = parseFloat(document.getElementById("savings-target").value);
    const date = document.getElementById("savings-date").value;
    
    try {
        await apiRequest("/api/savings", {
            method: "POST",
            body: JSON.stringify({ goal_name: goalName, target_amount: target, target_date: date })
        });
        showToast("Savings Goal configured successfully.", "success");
        refreshTabData(activeTab);
    } catch (err) {
        showToast(err.message, "danger");
    }
}

// TAB 5: REPORTS SUMMARY
async function loadReports() {
    try {
        const summary = await apiRequest("/api/reports/summary");
        
        // Draw Health meter gauge
        const score = summary.health_score;
        document.getElementById("health-gauge-value").innerText = `${score}%`;
        
        // Gauge visual styling using conic gradient
        const circle = document.getElementById("health-gauge-circle");
        let levelText = "Critical Action Needed";
        let colorTheme = "#ef4444";
        let lvlClass = "danger";
        
        if (score >= 80) {
            levelText = "Optimal Financial Health";
            colorTheme = "#10b981";
            lvlClass = "green";
        } else if (score >= 50) {
            levelText = "Moderate Status";
            colorTheme = "#f57c00";
            lvlClass = "yellow";
        }
        
        circle.style.background = `radial-gradient(#0f172a 55%, transparent 56%), conic-gradient(${colorTheme} 0% ${score}%, rgba(255, 255, 255, 0.1) ${score}% 100%)`;
        
        const lvlEl = document.getElementById("health-gauge-level");
        lvlEl.innerText = levelText;
        lvlEl.className = `health-level ${lvlClass}`;
        
        // Load ML Predictions
        document.getElementById("forecast-next-month-value").innerText = `$${summary.next_month_forecast.toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2})}`;
        
        // Render forecasting line chart
        renderForecastLineChart([3100, 3450, 3200, summary.current_month_spend], summary.next_month_forecast);
        
        // Load Anomaly list
        const anomList = document.getElementById("anomalies-list");
        anomList.innerHTML = "";
        if (summary.anomalies_detected.length === 0) {
            anomList.innerHTML = `<div class="empty-state">No transaction anomalies detected.</div>`;
        } else {
            summary.anomalies_detected.forEach(anom => {
                const item = document.createElement("div");
                item.className = "anomaly-item";
                item.innerHTML = `
                    <div class="anomaly-title-row">
                        <span>⚠️ ${anom.merchant_name} (${anom.category})</span>
                        <span>$${anom.amount.toFixed(2)}</span>
                    </div>
                    <p class="anomaly-desc">${anom.reason}</p>
                `;
                anomList.appendChild(item);
            });
        }
        
        // Load Savings suggestions list
        const recsUl = document.getElementById("recommendations-ul");
        recsUl.innerHTML = "";
        summary.savings_recommendations.forEach(r => {
            const li = document.createElement("li");
            li.innerHTML = r;
            recsUl.appendChild(li);
        });
        
    } catch (err) {
        showToast("Error updating reporting structures.", "danger");
    }
}

function renderForecastLineChart(history, forecast) {
    const ctx = document.getElementById("forecastChart").getContext("2d");
    
    const labels = ["Mar", "Apr", "May", "Jun (Current)", "Jul (Predicted)"];
    const data = [...history, forecast];
    
    if (charts["forecast"]) {
        charts["forecast"].destroy();
    }
    
    charts["forecast"] = new Chart(ctx, {
        type: "line",
        data: {
            labels,
            datasets: [{
                label: "Monthly Outflow ($)",
                data,
                borderColor: "#3b82f6",
                backgroundColor: "rgba(59, 130, 246, 0.15)",
                borderWidth: 2,
                fill: true,
                tension: 0.3
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { ticks: { color: "#94a3b8", font: { size: 10 } }, grid: { display: false } },
                y: { ticks: { color: "#94a3b8", font: { size: 10 } }, grid: { color: "rgba(255,255,255,0.05)" } }
            }
        }
    });
}

async function exportTransactionsCSV() {
    try {
        const response = await apiRequest("/api/reports/download?report_type=monthly");
        const blob = await response.blob();
        
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `monthly_report_${new Date().toISOString().slice(0,10)}.csv`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        showToast("Export completed successfully.", "success");
    } catch (err) {
        showToast("Export error.", "danger");
    }
}

// TAB 6: SETTINGS
async function loadSettings() {
    try {
        const me = await apiRequest("/api/auth/me");
        document.getElementById("settings-email").value = me.email;
        document.getElementById("settings-role").value = me.role === "admin" ? "System Administrator" : "Standard Client Account";
        
        const mfaBadge = document.getElementById("mfa-status-badge");
        const mfaQrContainer = document.getElementById("settings-mfa-qr-container");
        
        if (me.is_mfa_enabled) {
            mfaBadge.innerText = "Enabled";
            mfaBadge.className = "badge-status-green";
            mfaQrContainer.classList.remove("hidden");
        } else {
            mfaBadge.innerText = "Disabled";
            mfaBadge.className = "badge-status";
            mfaQrContainer.classList.add("hidden");
        }
    } catch (err) {
        showToast("Error updating settings panel.", "danger");
    }
}

// TAB 7: ADMIN METRICS
async function loadAdminMetrics() {
    try {
        const metrics = await apiRequest("/api/admin/metrics");
        const usersList = await apiRequest("/api/admin/users");
        
        document.getElementById("admin-users-count").innerText = metrics.total_users;
        document.getElementById("admin-txs-count").innerText = metrics.total_transactions;
        document.getElementById("admin-accuracy-val").innerText = metrics.model_accuracy;
        document.getElementById("admin-mfa-count").innerText = metrics.active_mfa_users;
        
        // Injected admin table rows
        const tbody = document.getElementById("admin-users-table-body");
        tbody.innerHTML = "";
        usersList.forEach(u => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td><code>${u.id.slice(0, 8)}...</code></td>
                <td><strong>${u.email}</strong></td>
                <td><span class="badge-tag">${u.role.toUpperCase()}</span></td>
                <td>${u.is_mfa_enabled ? '🟢 Active TOTP' : '🔴 Unsecured'}</td>
            `;
            tbody.appendChild(tr);
        });
        
        // Render API usage metrics graph
        renderApiHitsChart(metrics.api_endpoint_hits);
    } catch (err) {
        showToast("Admin access denied or backend API sync failed.", "danger");
    }
}

function renderApiHitsChart(apiHits) {
    const ctx = document.getElementById("apiHitsChart").getContext("2d");
    const labels = Object.keys(apiHits).map(k => k.replace("_hits", "").toUpperCase());
    const data = Object.values(apiHits);
    
    if (charts["admin_api"]) {
        charts["admin_api"].destroy();
    }
    
    charts["admin_api"] = new Chart(ctx, {
        type: "bar",
        data: {
            labels,
            datasets: [{
                data,
                backgroundColor: "rgba(139, 92, 246, 0.4)",
                borderColor: "#8b5cf6",
                borderWidth: 1.5,
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { ticks: { color: "#94a3b8", font: { size: 10 } }, grid: { display: false } },
                y: { ticks: { color: "#94a3b8", font: { size: 10 } }, grid: { color: "rgba(255,255,255,0.05)" } }
            }
        }
    });
}

// ----------------- FLOATING AI CHAT INTEGRATION -----------------

function toggleChatDrawer() {
    const drawer = document.getElementById("chat-drawer");
    drawer.classList.toggle("open");
}

async function handleSendChatMessage(event) {
    event.preventDefault();
    const input = document.getElementById("chat-input");
    const text = input.value.trim();
    if (!text) return;
    
    input.value = "";
    appendChatMessage("user", text);
    
    try {
        const data = await apiRequest("/api/chatbot/message", {
            method: "POST",
            body: JSON.stringify({ message: text })
        });
        
        appendChatMessage("ai", data.response);
    } catch (err) {
        appendChatMessage("ai", "Sorry, I ran into a local communication error. Please try again.");
    }
}

function sendPresetChatMessage(text) {
    appendChatMessage("user", text);
    toggleChatDrawer(); // focus open
    
    apiRequest("/api/chatbot/message", {
        method: "POST",
        body: JSON.stringify({ message: text })
    }).then(data => {
        appendChatMessage("ai", data.response);
    }).catch(() => {
        appendChatMessage("ai", "Failed to retrieve local query response.");
    });
}

function appendChatMessage(sender, message) {
    const container = document.getElementById("chat-messages");
    const bubble = document.createElement("div");
    bubble.className = `chat-bubble ${sender}`;
    
    // Support basic markdown inside chatbot bubbles
    bubble.innerHTML = message.replace(/\n/g, "<br>").replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
    
    container.appendChild(bubble);
    container.scrollTop = container.scrollHeight;
}

// ----------------- MODALS BANK LINKS SIMULATOR -----------------

function openBankLinkModal() {
    document.getElementById("bank-link-modal").classList.remove("hidden");
    document.getElementById("bank-sync-loader").classList.add("hidden");
    document.querySelectorAll(".bank-options-list button").forEach(b => b.removeAttribute("disabled"));
}

function closeBankLinkModal() {
    document.getElementById("bank-link-modal").classList.add("hidden");
}

async function executeMockBankLink(institution) {
    document.querySelectorAll(".bank-options-list button").forEach(b => b.setAttribute("disabled", "true"));
    document.getElementById("bank-sync-loader").classList.remove("hidden");
    
    // Simulate transaction ingest delay (1.5 seconds)
    setTimeout(async () => {
        try {
            await apiRequest("/api/bank/link", {
                method: "POST",
                body: JSON.stringify({
                    public_token: "public-sandbox-" + Math.random().toString(36).slice(2, 9),
                    institution_name: institution
                })
            });
            
            showToast(`Linking to ${institution} completed!`, "success");
            closeBankLinkModal();
            refreshTabData(activeTab);
        } catch (err) {
            showToast("Sync ingestion failed.", "danger");
            closeBankLinkModal();
        }
    }, 1500);
}

// ----------------- SAVINGS ALLOCATIONS -----------------

function openSavingsAllocateModal(goalId, goalName) {
    document.getElementById("allocate-goal-id").value = goalId;
    document.getElementById("allocate-modal-desc").innerText = `Transfer funds from your Checking account into: ${goalName}`;
    document.getElementById("savings-allocate-modal").classList.remove("hidden");
}

function closeSavingsAllocateModal() {
    document.getElementById("savings-allocate-modal").classList.add("hidden");
}

async function executeAllocation(event) {
    event.preventDefault();
    const goalId = document.getElementById("allocate-goal-id").value;
    const amount = parseFloat(document.getElementById("allocate-amount-input").value);
    
    try {
        await apiRequest("/api/savings/allocate", {
            method: "POST",
            body: JSON.stringify({ goal_id: goalId, amount })
        });
        showToast("Funds allocated successfully.", "success");
        closeSavingsAllocateModal();
        refreshTabData(activeTab);
    } catch (err) {
        showToast(err.message, "danger");
    }
}

// Global Notification bar toggles
function toggleNotificationsMenu() {
    document.getElementById("notif-dropdown").classList.toggle("hidden");
}

// Check local storage on session init
window.addEventListener("DOMContentLoaded", () => {
    const token = localStorage.getItem("jwt_token");
    if (token) {
        switchView("app");
    } else {
        switchView("landing");
    }
});
