# app_final_run.py

import pandas as pd
from prophet import Prophet
import joblib
from flask import Flask, render_template
from datetime import datetime, timedelta
import os
import json
import numpy as np # Ensure numpy is imported if needed in other parts

# Flask App Initialization
app = Flask(__name__, template_folder='templates') # templates folder ka path

# --- CONFIGURATION (Common to all components) ---
CSV_FILE = 'transactions_1year.csv'
TOTAL_GOAL_AMOUNT = 15000.00
IMPULSE_THRESHOLD = 800.00
IVP_MODEL_FILENAME = 'prophet_ivp_model.pkl'
CLASSIFIER_MODEL = 'transaction_classifier.pkl'
VECTORIZER = 'vectorizer.pkl'
FUTURE_DAYS = 7
MOCK_AI_SAVINGS = 5000.00 # Demo: AI ne ₹5000 save kiye hain

# --- PART 1: IVP Logic (Load and Predict Helpers) ---

def load_prophet_model(filename):
    if os.path.exists(filename):
        return joblib.load(filename)
    return None

def save_prophet_model(model, filename):
    joblib.dump(model, filename)

def load_and_prepare_data(csv_path):
    # ... (Your existing load_and_prepare_data function code remains the same)
    try:
        df = pd.read_csv(csv_path)
    except FileNotFoundError:
        return None
    
    income_df = df[(df['type'] == 'CREDIT') & (df['is_volatile_income'] == 1)].copy()
    income_df['date'] = pd.to_datetime(income_df['date'])
    daily_income = income_df.groupby('date')['amount'].sum().reset_index()

    all_dates = pd.date_range(start=daily_income['date'].min(), end=daily_income['date'].max(), freq='D')
    prophet_df = daily_income.set_index('date').reindex(all_dates, fill_value=0).reset_index()
    prophet_df.columns = ['ds', 'y'] 
    
    return prophet_df

def get_ivp_forecast():
    """IVP Logic - Income Volatility Predictor"""
    prophet_df = load_and_prepare_data(CSV_FILE)
    if prophet_df is None:
        # Fallback Mock Data (if CSV not found)
        total_safe_income = 627.03 
        daily_predictions = [ {"ds": f"2025-10-{i+15:02d}", "yhat": 200, "yhat_lower": 100, "yhat_upper": 300} for i in range(7) ]
        return total_safe_income, daily_predictions

    # Load or Train Model (Existing logic)
    prophet_model = load_prophet_model(IVP_MODEL_FILENAME)
    if prophet_model is None:
        print("Training new IVP Model...")
        prophet_model = Prophet(weekly_seasonality=True, yearly_seasonality=True, seasonality_prior_scale=10.0)
        prophet_model.fit(prophet_df)
        save_prophet_model(prophet_model, IVP_MODEL_FILENAME)

    # Forecast and Correct (Existing logic)
    future = prophet_model.make_future_dataframe(periods=FUTURE_DAYS)
    forecast = prophet_model.predict(future)
    forecast_next_n_days = forecast.tail(FUTURE_DAYS)[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].copy()

    min_value = forecast_next_n_days['yhat_lower'].min()
    if min_value < 0:
        shift_amount = abs(min_value) + 10 
        forecast_next_n_days[['yhat', 'yhat_lower', 'yhat_upper']] += shift_amount
    
    total_safe_income = forecast_next_n_days['yhat_lower'].sum()
    daily_predictions = forecast_next_n_days.to_dict('records')
    
    return total_safe_income, daily_predictions

# --- PART 2: Balancer Logic (Load Data and Decisions) ---

def load_data():
    """Load CSV data and calculate realistic metrics"""
    try:
        df = pd.read_csv(CSV_FILE)
        df['date'] = pd.to_datetime(df['date'])
        
        # FIX: Realistic Current Mock Balance
        # Instead of cumulative 1-year sum, let's use a mocked realistic balance
        current_mock_balance = 25000.00 
        
        rent = 5500.00
        emi = 1500.00
        fixed_expenses_monthly = rent + emi
        
        # Calculate Expense Breakdown (Mocking/Placeholder for Classifier output)
        expense_breakdown = {
            'labels': ['Food', 'Transport', 'Housing', 'Impulse', 'Other'],
            'data': [30, 25, 20, 15, 10] 
        }
        
        return df, round(current_mock_balance, 2), fixed_expenses_monthly, expense_breakdown
    except Exception as e:
        print(f"Error in load_data: {e}")
        # Robust Fallback
        return None, 25000.0, 7000.0, {'labels': [], 'data': []}

def run_balancer_logic(df, current_balance, ivp_safe_income_total, fixed_expenses_monthly):
    """Balancer Agent Logic - Core decision making"""
    
    required_buffer = fixed_expenses_monthly / 4  # Quarter of fixed expenses
    
    auto_save_amount = 0
    reason = "ON TRACK: Building Security."
    health_color = "green"
    
    # RULE A: Auto-Save Check (Goal Based) - MOCKING
    # Let's mock a goal for the demo: save 5% of current balance if possible
    save_target = current_balance * 0.05 
    
    if current_balance < required_buffer * 1.5: # If balance is only 1.5x buffer, don't save goal money
        auto_save_amount = 0
    elif save_target > 50: # If saving target is significant (over ₹50)
        auto_save_amount = round(min(save_target, 500.00), 2) # Save max ₹500
        reason = f"GOAL ALIGNMENT: Auto-saving for your monthly target."


    # RULE B: Impulse Check
    nudge_message = "All clear! Your spending patterns look healthy."
    
    # Mocking impulse spending detection (Assuming impulse was high this week for a demo)
    impulse_spending_7days = 1000.00 # Mocking a high impulse spend for the demo
    
    if impulse_spending_7days > IMPULSE_THRESHOLD:
        health_color = "orange"
        overspent = round(impulse_spending_7days - IMPULSE_THRESHOLD, 2)
        nudge_message = f"⚠️ IMPULSE ALERT! Overspent ₹{overspent} this week. Protect goals now."
        # If impulse is high, reduce auto save to zero for that day
        auto_save_amount = 0
        
    # Final Status Decision
    if health_color == "red":
        final_status = "HIGH RISK: Immediate Action Needed"
    elif health_color == "orange":
        final_status = "CAUTION: Behavioral Nudges Active"
    else:
        final_status = reason
    
    return {
        'current_balance': current_balance,
        'required_buffer': round(required_buffer, 2),
        'save_amount': auto_save_amount,
        'final_status': final_status,
        'nudge_advice': nudge_message,
        'rent_goal': fixed_expenses_monthly,
        'health_color': health_color
    }

# --- PART 3: Flask Routing and Integration ---

@app.route('/platform')
def platform():
    # 1. Get ALL ML Data
    total_safe_income, daily_forecast = get_ivp_forecast()
    
    # 2. Load Data and Run Agent
    df, current_balance, fixed_expenses_monthly, expense_breakdown = load_data()
    balancer_results = run_balancer_logic(df, current_balance, total_safe_income, fixed_expenses_monthly)
    
    # 3. Compile Final Data for HTML
    
    # FIX: Activity Log ko dynamic banana
    activity_log = [
        {"log": f"💰 AI Auto-Save: ₹{balancer_results['save_amount']:,.2f}", "time": "Just Now"},
        {"log": f"📊 IVP updated forecast: ₹{total_safe_income:,.2f}", "time": "2 hours ago"},
        {"log": f"✅ Balance checked against Monthly Goal", "time": "2 hours ago"},
        {"log": f"Analysed {len(df) if df is not None else 0} total transactions", "time": "1 day ago"}
    ]
    
    # Goal Progress calculation
    rent_progress_percent = min((MOCK_AI_SAVINGS / balancer_results['rent_goal']) * 100, 100)
    
    ui_data = {
        # Status/Health
        'health_status': balancer_results['final_status'],
        'health_color': balancer_results['health_color'],
        
        # Buffer Status
        'available_balance': f"₹{balancer_results['current_balance']:,.2f}",
        'required_buffer': f"₹{balancer_results['required_buffer']:,.2f}",
        
        # IVP & Nudge
        'total_safe_income': f"₹{total_safe_income:,.2f}",
        'nudge_advice': balancer_results['nudge_advice'],
        
        # Logs/Activity (FIXED)
        'ai_activity_log': activity_log,
        
        # Goals (FIXED)
        'rent_goal_amount': f"₹{balancer_results['rent_goal']:,.2f}",
        'current_rent_saved': f"₹{MOCK_AI_SAVINGS:,.2f}",
        'rent_progress_percent': round(rent_progress_percent, 2),
        
        # Chart Data
        'ivp_chart_data': json.dumps(daily_forecast),
        'expense_chart_data': json.dumps(expense_breakdown)
    }

    return render_template('platform_standalone.html', data=ui_data)

@app.route('/')
def home():
    return platform()

if __name__ == '__main__':
    # You must run classifier_trainer.py first to create PKL files
    print("\n--- Starting FutureBridge AI Coach (Final Run) ---")
    print("🌐 Access your dashboard at: http://127.0.0.1:5000/platform")
    app.run(debug=True)