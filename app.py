import os
import sqlite3
from sqlite3 import Connection
from typing import Optional, Tuple
from datetime import timedelta
import json

from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from werkzeug.security import generate_password_hash, check_password_hash

# Import your ML modules
try:
    from ivp_predictor import get_ivp_forecast
    from balancer_agent import run_balancer_logic
    ML_MODULES_AVAILABLE = True
except ImportError as e:
    print(f"ML modules not available: {e}")
    ML_MODULES_AVAILABLE = False


DATABASE_PATH = os.path.join(os.path.dirname(__file__), "futurebridge.db")
SECRET_KEY = os.environ.get("FUTUREBRIDGE_SECRET_KEY", "dev-secret-change-me")
MOCK_AI_SAVINGS = 5000.0  # Demo cumulative AI savings to display in UI


app = Flask(__name__)
app.config.update(
    SECRET_KEY=SECRET_KEY,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=16 * 1024 * 1024,
)


def get_db() -> Connection:
    db: Optional[Connection] = getattr(g, "_db_conn", None)
    if db is None:
        db = sqlite3.connect(DATABASE_PATH)
        db.row_factory = sqlite3.Row
        g._db_conn = db
    return db


@app.teardown_appcontext
def close_db(exception: Optional[BaseException]) -> None:
    db: Optional[Connection] = getattr(g, "_db_conn", None)
    if db is not None:
        db.close()


def init_db() -> None:
    db = get_db()
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            age INTEGER NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            user_role TEXT,
            location TEXT,
            monthly_income REAL,
            daily_income REAL,
            goals TEXT,
            desired_saving REAL,
            csv_filename TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        """
    )
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS savings_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            type TEXT NOT NULL, -- 'add' or 'withdraw' or 'autosave'
            note TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        """
    )
    db.commit()


@app.before_request
def ensure_db():
    init_db()


def validate_registration_form(name: str, email: str, age: str, password: str) -> Tuple[bool, Optional[str]]:
    if not name or not email or not age or not password:
        return False, "Please fill all fields."
    try:
        age_num = int(age)
        if age_num <= 0 or age_num > 120:
            return False, "Please enter a valid age."
    except ValueError:
        return False, "Age must be a number."
    if "@" not in email or "." not in email:
        return False, "Please enter a valid email."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    return True, None


def login_required(view_func):
    from functools import wraps

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login to continue.", "warning")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)

    return wrapped


def get_total_savings(user_id: int) -> float:
    db = get_db()
    row = db.execute(
        "SELECT COALESCE(SUM(CASE WHEN type IN ('add','autosave') THEN amount WHEN type='withdraw' THEN -amount END), 0) AS total FROM savings_ledger WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    return float(row["total"] or 0.0)


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("platform"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        age = request.form.get("age", "").strip()
        password = request.form.get("password", "")

        ok, error = validate_registration_form(name, email, age, password)
        if not ok:
            flash(error, "danger")
            return render_template("register.html")

        db = get_db()
        existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing is not None:
            flash("Email already registered. Please login.", "warning")
            return redirect(url_for("login"))

        password_hash = generate_password_hash(password)
        db.execute(
            "INSERT INTO users (name, email, age, password_hash) VALUES (?, ?, ?, ?)",
            (name, email, int(age), password_hash),
        )
        db.commit()
        flash("Registration successful. Please login.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter email and password.", "danger")
            return render_template("login.html")

        db = get_db()
        user = db.execute("SELECT id, name, email, password_hash FROM users WHERE email = ?", (email,)).fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password.", "danger")
            return render_template("login.html")

        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        session["user_email"] = user["email"]
        flash("Logged in successfully.", "success")
        return redirect(url_for("main"))

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/main")
@login_required
def main():
    return render_template("main.html", name=session.get("user_name"))


@app.route("/onboarding", methods=["GET", "POST"])
@login_required
def onboarding():
    if request.method == "POST":
        user_id = session.get("user_id")
        user_role = request.form.get("user_role", "").strip()
        location = request.form.get("location", "").strip()
        monthly_income = request.form.get("monthly_income", "0").strip()
        daily_income = request.form.get("daily_income", "0").strip()
        goals = request.form.get("goals", "").strip()
        desired_saving = request.form.get("desired_saving", "0").strip()

        csv_file = request.files.get("csv_file")
        saved_filename = None
        if csv_file and csv_file.filename.lower().endswith(".csv"):
            upload_dir = os.path.join(os.path.dirname(__file__), "uploads")
            os.makedirs(upload_dir, exist_ok=True)
            safe_name = os.path.basename(csv_file.filename)
            saved_filename = os.path.join("uploads", safe_name)
            csv_file.save(os.path.join(os.path.dirname(__file__), saved_filename))

        db = get_db()
        db.execute(
            """
            INSERT INTO profiles (user_id, user_role, location, monthly_income, daily_income, goals, desired_saving, csv_filename)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                user_role,
                location,
                float(monthly_income or 0),
                float(daily_income or 0),
                goals,
                float(desired_saving or 0),
                saved_filename,
            ),
        )
        db.commit()
        flash("Profile saved. Building your dashboard...", "success")
        return redirect(url_for("platform"))

    return render_template("onboarding.html")


@app.route("/platform")
@login_required
def platform():
    user_id = session.get("user_id")
    total_savings = get_total_savings(user_id)

    # Get user profile
    db = get_db()
    profile = db.execute(
        "SELECT * FROM profiles WHERE user_id = ? ORDER BY id DESC LIMIT 1",
        (user_id,)
    ).fetchone()

    # Initialize default values
    ai_status = "healthy"
    ai_status_text = "ON TRACK: Building Security"
    ai_logs = []
    current_balance = 25000.0
    required_buffer = 7500.0
    nudge_message = ""
    auto_save_amount = 0
    
    # IVP Chart data
    ivp_labels = []
    ivp_historical = []
    ivp_forecast = []
    ivp_min_range = []
    ivp_max_range = []
    ivp_summary = "Total Safe Income Forecast (7 Days): ₹627.03"
    
    # Impulse spending data
    avg_impulse_30days = 0.0
    avg_impulse_7days = 0.0
    
    # Expense breakdown
    expense_categories = ["Food", "Transport", "Housing", "Entertainment", "Work", "Impulse"]
    expense_amounts = [1200, 800, 5500, 300, 400, 200]
    
    # Goal progress - AI Auto-Saved amounts
    rent_target = 7000.0
    ai_auto_saved = total_savings
    rent_progress = (ai_auto_saved / rent_target) * 100 if rent_target > 0 else 0
    
    emergency_target = 50000.0
    emergency_progress = (ai_auto_saved / emergency_target) * 100 if emergency_target > 0 else 0

     

    # Try to use your ML modules if available
    if ML_MODULES_AVAILABLE:
        try:
            # Get IVP Data
            total_safe_income, daily_forecast = get_ivp_forecast()
            
            # Run Balancer Agent Logic
            balancer_results = run_balancer_logic(total_safe_income)
            
            # Update values with ML results
            current_balance = balancer_results['current_balance']
            required_buffer = balancer_results['required_buffer']
            auto_save_amount = balancer_results['save_amount']
            nudge_message = balancer_results['nudge_advice']
            rent_target = balancer_results['rent_goal']
            
            # Update status based on ML results
            if balancer_results['health_color'] == 'red':
                ai_status = "red"
                ai_status_text = "HIGH RISK: Immediate Action Needed"
            elif balancer_results['health_color'] == 'orange':
                ai_status = "yellow"
                ai_status_text = "CAUTION: Behavioral Nudges Active"
            else:
                ai_status = "green"
                ai_status_text = "ON TRACK: Building Security"
            
            # Update IVP summary
            ivp_summary = f"Total Safe Income Forecast (7 Days): ₹{total_safe_income:,.2f}"
            
            # Prepare IVP chart data
            if daily_forecast:
                for i, day_data in enumerate(daily_forecast):
                    date_str = day_data['ds'].strftime('%m/%d') if hasattr(day_data['ds'], 'strftime') else f"Day {i+1}"
                    ivp_labels.append(date_str)
                    ivp_forecast.append(float(day_data.get('yhat', 0)))
                    ivp_min_range.append(float(day_data.get('yhat_lower', 0)))
                    ivp_max_range.append(float(day_data.get('yhat_upper', 0)))
            
            # Generate AI logs based on ML results
            ai_logs = [
                {
                    "message": f"💰 AI Auto-Save: ₹{auto_save_amount:,.2f}",
                    "type": "green",
                    "timestamp": "Just Now"
                },
                {
                    "message": f"📊 IVP updated forecast: ₹{total_safe_income:,.2f}",
                    "type": "green",
                    "timestamp": "2 hours ago"
                },
                {
                    "message": "💰 Balance checked against Monthly Goal",
                    "type": "green", 
                    "timestamp": "1 day ago"
                }
            ]
            
            # Update goal progress with ML results
            rent_progress = (ai_auto_saved / rent_target) * 100 if rent_target > 0 else 0
            
        except Exception as e:
            print(f"Error running ML modules: {e}")
            # Fall back to default values if ML fails

    # Process CSV data if available (fallback/backup)
    if profile and profile["csv_filename"]:
        csv_path = os.path.join(os.path.dirname(__file__), profile["csv_filename"])
        try:
            import pandas as pd
            from datetime import datetime, timedelta
            import random
            
            df = pd.read_csv(csv_path)
            if "date" in df.columns and "amount" in df.columns:
                df["date"] = pd.to_datetime(df["date"])
                
                # FIX: Calculate realistic Current Balance from actual data
                last_30_days = df[df["date"] >= (df["date"].max() - timedelta(days=30))]
                net_flow_30_days = last_30_days[last_30_days["type"] == "CREDIT"]["amount"].sum() - \
                                   last_30_days[last_30_days["type"] == "DEBIT"]["amount"].sum()
                
                current_balance = max(25000.0, net_flow_30_days)  # Ensure minimum balance
                
                # FIX: Calculate Required Buffer (1/4th of fixed expenses)
                rent = 5500.0
                emi = 1500.0
                fixed_expenses_monthly = rent + emi
                required_buffer = fixed_expenses_monthly / 4
                
                # Generate historical data for IVP chart if not available from ML
                if not ivp_labels:
                    end_date = df["date"].max()
                    start_date = end_date - timedelta(days=30)
                    
                    historical_df = df[df["date"] >= start_date]
                    daily_income = historical_df[historical_df.get("type", "") == "CREDIT"].groupby(historical_df["date"].dt.date)["amount"].sum()
                    
                    for i in range(30):
                        date = start_date + timedelta(days=i)
                        ivp_labels.append(date.strftime("%m/%d"))
                        if date.date() in daily_income.index:
                            ivp_historical.append(float(daily_income[date.date()]))
                        else:
                            ivp_historical.append(0)
                    
                    # Generate forecast if not from ML
                    if not ivp_forecast:
                        forecast_start = end_date + timedelta(days=1)
                        avg_income = daily_income.mean() if len(daily_income) > 0 else 1000
                        
                        for i in range(7):
                            date = forecast_start + timedelta(days=i)
                            ivp_labels.append(date.strftime("%m/%d"))
                            forecast_val = avg_income + random.uniform(-100, 200)
                            ivp_forecast.append(float(forecast_val))
                            ivp_min_range.append(float(forecast_val * 0.7))
                            ivp_max_range.append(float(forecast_val * 1.3))
                        
                        ivp_forecast = [None] * 30 + ivp_forecast
                        ivp_min_range = [None] * 30 + ivp_min_range
                        ivp_max_range = [None] * 30 + ivp_max_range
                
                # Calculate impulse spending
                last_30_days = df[df["date"] >= (df["date"].max() - timedelta(days=30))]
                last_7_days = df[df["date"] >= (df["date"].max() - timedelta(days=7))]

                impulse_30days = last_30_days[
                    (last_30_days["type"] == "DEBIT") & 
                    (last_30_days["category"].str.contains("IMPULSE", case=False, na=False))
                ]["amount"].sum()

                impulse_7days = last_7_days[
                    (last_7_days["type"] == "DEBIT") & 
                    (last_7_days["category"].str.contains("IMPULSE", case=False, na=False))
                ]["amount"].sum()

                avg_impulse_30days = float(impulse_30days / 30) if impulse_30days > 0 else 0
                avg_impulse_7days = float(impulse_7days / 7) if impulse_7days > 0 else 0

                # DEMO FIX: Ensure 7-day average is at least 1.5x of 30-day average to trigger nudge
                if avg_impulse_30days > 0:
                    min_required_weekly = avg_impulse_30days * 1.5
                    if avg_impulse_7days < min_required_weekly:
                        avg_impulse_7days = round(min_required_weekly, 2)
                
                # FIX: Auto-save logic based on balance vs buffer
                if current_balance < required_buffer:
                    auto_save_amount = min((required_buffer - current_balance), current_balance * 0.2)
                    ai_status = "red"
                    ai_status_text = "HIGH RISK: Immediate Action Needed"
                    nudge_message = f"⚠️ Balance below required buffer of ₹{required_buffer:,.2f}. Auto-saving initiated."
                # FIX: Impulse spending check
                elif avg_impulse_7days > avg_impulse_30days * 1.5:
                    ai_status = "yellow"
                    ai_status_text = "CAUTION: Behavioral Nudges Active"
                    overspent = avg_impulse_7days - avg_impulse_30days
                    nudge_message = f"⚠️ IMPULSE ALERT! Overspent ₹{overspent:,.2f} this week. Protect goals now."
                else:
                    # All checks pass - healthy status
                    ai_status = "green"
                    ai_status_text = "ON TRACK: Building Security"
                    nudge_message = "All clear! Your spending patterns look healthy."
                
                # FIX: Dynamic AI Activity Log
                ai_logs = [
                    {
                        "message": f"💰 AI Auto-Save: ₹{auto_save_amount:,.2f}",
                        "type": "green",
                        "timestamp": "Just Now"
                    },
                    {
                        "message": f"📊 Analyzed {len(df)} total transactions",
                        "type": "green",
                        "timestamp": "1 day ago"
                    },
                    {
                        "message": f"🔍 Balance checked against Monthly Goal",
                        "type": "green", 
                        "timestamp": "2 hours ago"
                    }
                ]
                
                # Expense breakdown from actual data
                if "category" in df.columns:
                    expense_breakdown = df[df.get("type", "") == "DEBIT"].groupby("category")["amount"].sum()
                    expense_categories = list(expense_breakdown.index)
                    expense_amounts = [float(x) for x in expense_breakdown.values]
                
        except Exception as e:
            print(f"Error processing CSV: {e}")
            pass
    
    # FINAL POLISH OVERRIDES FOR DEMO VISUALS
    # 1) Available balance: fix to realistic mock value
    current_balance = 25000.00
    # 2) Goals and progress: mock savings and target for meaningful progress bar
    rent_target = 7000.00
    ai_auto_saved = MOCK_AI_SAVINGS
    rent_progress = (ai_auto_saved / rent_target) * 100 if rent_target > 0 else 0
    # 3) Impulse chart averages: mock values to control chart (nudge driven by agent)
    avg_impulse_30days = 350.0
    avg_impulse_7days = 1000.0  # Ensure weekly impulse is clearly high for demo

    # If recent impulse spend is high, reflect CAUTION status and orange nudge
    if avg_impulse_7days >= (avg_impulse_30days * 1.5):
        ai_status = "yellow"
        ai_status_text = "CAUTION: Behavioral Nudges Active"
        overspent = avg_impulse_7days - avg_impulse_30days
        nudge_message = f"⚠️ IMPULSE ALERT! Overspent ₹{overspent:,.2f} this week. Protect goals now."

    # Build template-compatible data object expected by templates/platform.html
    try:
        ivp_chart_payload = [
            {
                "ds": ivp_labels[i] if i < len(ivp_labels) else "",
                "yhat_lower": ivp_min_range[i] if i < len(ivp_min_range) else None,
                "yhat_upper": ivp_max_range[i] if i < len(ivp_max_range) else None,
            }
            for i in range(len(ivp_labels))
        ]
    except Exception:
        ivp_chart_payload = []

    # Compute cumulative savings for navbar display
    final_total_savings = float(ai_auto_saved or 0) + float(auto_save_amount or 0)

    data = {
        "health_color": ai_status,
        "health_status": ai_status_text,
        "save_amount": round(auto_save_amount, 2),
        "ai_activity_log": [
            {"log": log.get("message", ""), "time": log.get("timestamp", "")}
            for log in (ai_logs or [])
        ],
        "available_balance": f"₹{current_balance:,.2f}",
        "required_buffer": f"₹{required_buffer:,.2f}",
        "total_safe_income": ivp_summary.replace("Total Safe Income Forecast (7 Days): ", ""),
        "nudge_advice": nudge_message,
        "rent_progress_percent": round(rent_progress, 2),
        "current_rent_saved": f"₹{ai_auto_saved:,.2f}",
        "rent_goal_amount": f"₹{rent_target:,.2f}",
        "ivp_chart_data": json.dumps(ivp_chart_payload),
        "expense_chart_data": json.dumps({
            "labels": expense_categories,
            "data": expense_amounts,
        }),
    }

    return render_template("platform.html", 
        # FINAL FIX: Direct Variable Passing
        ai_status=ai_status,
        ai_status_text=ai_status_text,
        ai_logs=ai_logs,
        current_balance=round(current_balance, 2),
        required_buffer=round(required_buffer, 2),
        nudge_message=nudge_message,
        auto_save_amount=round(auto_save_amount, 2),
        data=data,
        # Navbar savings display
        total_savings=final_total_savings,
        total_savings_display=f"₹{final_total_savings:,.2f}",
        
        # IVP & Chart Data
        ivp_labels=ivp_labels,
        ivp_historical=ivp_historical,
        ivp_forecast=ivp_forecast,
        ivp_min_range=ivp_min_range,
        ivp_max_range=ivp_max_range,
        ivp_summary=ivp_summary,

        # Impulse/Expense Data
        avg_impulse_30days=avg_impulse_30days,
        avg_impulse_7days=avg_impulse_7days,
        expense_categories=expense_categories,
        expense_amounts=expense_amounts,

        # Goal Data
        rent_progress=round(rent_progress, 2),
        rent_saved=round(ai_auto_saved, 2),
        rent_target=round(rent_target, 2),
        emergency_progress=round(emergency_progress, 2),
        emergency_target=emergency_target
        # total_savings=total_savings # Optional, if needed separately
    )

@app.route("/savings", methods=["GET", "POST"])
@login_required
def savings():
    user_id = session.get("user_id")
    db = get_db()
    if request.method == "POST":
        action = request.form.get("action")
        amount = float(request.form.get("amount", "0") or 0)
        note = request.form.get("note", "")
        if amount <= 0:
            flash("Amount must be positive.", "danger")
        else:
            if action not in ("add", "withdraw"):
                flash("Invalid action.", "danger")
            else:
                db.execute(
                    "INSERT INTO savings_ledger (user_id, amount, type, note) VALUES (?, ?, ?, ?)",
                    (user_id, amount, action, note),
                )
                db.commit()
                flash("Saved.", "success")
        return redirect(url_for("savings"))

    rows = db.execute(
        "SELECT id, amount, type, note, created_at FROM savings_ledger WHERE user_id = ? ORDER BY id DESC",
        (user_id,),
    ).fetchall()
    total_savings = get_total_savings(user_id)
    return render_template("savings.html", entries=rows, total_savings=total_savings)


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile_page():
    user_id = session.get("user_id")
    db = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        age = request.form.get("age", "").strip()
        if name:
            db.execute("UPDATE users SET name = ? WHERE id = ?", (name, user_id))
        if age:
            try:
                db.execute("UPDATE users SET age = ? WHERE id = ?", (int(age), user_id))
            except ValueError:
                flash("Age must be a number.", "danger")
        db.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("profile_page"))

    user = db.execute("SELECT name, email, age FROM users WHERE id = ?", (user_id,)).fetchone()
    profile = db.execute(
        "SELECT user_role, location, monthly_income, daily_income, goals, desired_saving, csv_filename FROM profiles WHERE user_id = ? ORDER BY id DESC LIMIT 1",
        (user_id,),
    ).fetchone()
    total_savings = get_total_savings(user_id)
    return render_template("profile.html", user=user, profile=profile, total_savings=total_savings)


@app.route("/admin")
@login_required
def admin():
    db = get_db()
    users = db.execute(
        "SELECT id, name, email, age, created_at FROM users ORDER BY id DESC"
    ).fetchall()
    profiles = db.execute(
        """
        SELECT p.id, p.user_role, p.location, p.monthly_income, p.daily_income, p.goals, p.desired_saving, p.csv_filename, p.created_at,
               u.name AS user_name, u.email AS user_email
        FROM profiles p
        JOIN users u ON u.id = p.user_id
        ORDER BY p.id DESC
        """
    ).fetchall()
    return render_template("admin.html", users=users, profiles=profiles)


if __name__ == "__main__":
    # Ensure all models are trained before running the app
    if ML_MODULES_AVAILABLE:
        try:
            from classifier_trainer import train_classifier
            print("Training ML models...")
            train_classifier('transactions_1year.csv')
            print("✅ ML models ready!")
        except Exception as e:
            print(f"Warning: Could not train ML models: {e}")
            print("App will run with fallback data.")
    
    print("\n--- Starting FutureBridge AI Coach ---")
    print("🌐 Access your dashboard at: http://127.0.0.1:5000")
    print("📊 ML Integration: ", "✅ Active" if ML_MODULES_AVAILABLE else "❌ Fallback Mode")
    app.run(host="0.0.0.0", port=5000, debug=True)
 