# balancer_agent.py

import pandas as pd
import joblib
from datetime import datetime, timedelta
import json
import os # For checking if PKL files exist

# --- Configuration (Common to all components) ---
CSV_FILE = 'transactions_1year.csv'
TOTAL_GOAL_AMOUNT = 15000.00  # User's total monthly goal (e.g., Fixed + Savings)
IMPULSE_THRESHOLD = 800.00    # Nudge trigger point
CLASSIFIER_MODEL = 'transaction_classifier.pkl'
VECTORIZER = 'vectorizer.pkl'
MOCK_AI_SAVINGS = 5000.00 # Demo: AI ne ab tak kitna save kiya hai (for Goal Progress)

# --- Data Loading (Current Balance & Setup) ---
def load_data():
    try:
        df = pd.read_csv(CSV_FILE)
        df['date'] = pd.to_datetime(df['date'])
    except FileNotFoundError:
        # Robust Fallback in case CSV is missing
        print(f"Error: {CSV_FILE} not found. Using mock data for balance.")
        return None, 25000.00, 7000.00

    # FIX: Override with a realistic fixed demo balance to avoid runaway sums
    current_mock_balance = 25000.00

    rent = 5500.00
    emi = 1500.00
    fixed_expenses_monthly = rent + emi

    return df, round(current_mock_balance, 2), fixed_expenses_monthly

# --- Core Logic ---
def run_balancer_logic(ivp_safe_income_total):
    df, current_balance, fixed_expenses_monthly = load_data()
    
    # Load Models for Impulse Check (Skip if PKL files not found - for robustness)
    try:
        classifier = joblib.load(CLASSIFIER_MODEL)
        vectorizer = joblib.load(VECTORIZER)
    except FileNotFoundError:
        print("Warning: PKL models not found. Running Balancer without full impulse check.")

    # 1. --- Initialization ---
    required_buffer = fixed_expenses_monthly / 4 # Quarter of fixed expenses as safe buffer
    
    auto_save_amount = 0
    reason = "ON TRACK: Building Security."
    health_color = "green"
    nudge_message = "All clear! Your spending patterns look healthy."
    
    # 2. --- RULE A: High Risk / Emergency Check ---
    if current_balance < required_buffer:
        health_color = "red"
        save_target = required_buffer - current_balance
        # Max 50% of current balance for immediate risk mitigation
        auto_save_amount = max(50.00, min(save_target, current_balance * 0.5)) 
        auto_save_amount = round(auto_save_amount, 2)
        reason = f"HIGH RISK: Balance below required buffer of ₹{required_buffer:,.2f}."
    
    # 3. --- RULE B: Goal-Based Auto-Save (Only if NOT in HIGH RISK) ---
    elif current_balance > (required_buffer * 1.5): # Only save if balance is 1.5x the buffer
        # Calculate remaining savings goal for the month (Mocking this calculation)
        GOAL_REMAINING = TOTAL_GOAL_AMOUNT - MOCK_AI_SAVINGS 
        
        if GOAL_REMAINING > 100:
            # Save 10% of current balance, but not more than remaining goal, and max ₹500
            save_amount = min(current_balance * 0.10, GOAL_REMAINING, 500.00)
            auto_save_amount = round(save_amount, 2)
            
            if auto_save_amount > 0:
                 reason = f"GOAL ALIGNMENT: Auto-saving for monthly target."
                 health_color = "green" # Remains Green/Healthy
    
    # 4. --- RULE C: Behavioral Nudge Check ---
    if df is not None:
        last_7_days = df[df['date'] >= (df['date'].max() - timedelta(days=7))]
        
        # Check for 'IMPULSE' spending 
        impulse_spending_7days = last_7_days[
            (last_7_days['type'] == 'DEBIT') & 
            (last_7_days['category'].str.contains('IMPULSE', case=False, na=False))
        ]['amount'].sum()
        
        if impulse_spending_7days > IMPULSE_THRESHOLD:
            # If high impulse, only change the Nudge message, not the auto-save action
            health_color = "orange" 
            overspent = round(impulse_spending_7days - IMPULSE_THRESHOLD, 2)
            nudge_message = (
                f"⚠️ IMPULSE ALERT! Last 7 days, you overspent ₹{overspent:,.2f}. "
                f"Transfer ₹{overspent:,.2f} now to protect your goals."
            )

    # 5. --- Final Status Decision (Priority: Red > Orange > Green) ---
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

if __name__ == '__main__':
    # Mock IVP Total Income for testing Balancer Agent
    mock_ivp_total = 627.03 
    result = run_balancer_logic(mock_ivp_total)
    print(json.dumps(result, indent=4))