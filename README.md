# FutureBridge AI Coach 🚀

A comprehensive AI-powered financial dashboard for gig workers and small business owners, featuring real-time income prediction, automated savings, and intelligent financial coaching.

## 🌟 Features

### 🤖 AI-Powered Analytics
- **Income Volatility Predictor (IVP)**: Uses Prophet ML model to forecast income patterns
- **Transaction Classifier**: Automatically categorizes expenses using ML
- **Balancer Agent**: Intelligent auto-save and risk assessment system

### 📊 Interactive Dashboard
- **3-Column Layout**: Optimized for desktop viewing
- **Real-time Charts**: Income forecasts, spending analysis, expense breakdowns
- **Smart Notifications**: Context-aware financial advice and alerts

### 💰 Financial Management
- **Auto-Save Logic**: Intelligent savings based on income patterns
- **Goal Tracking**: Progress bars for rent, emergency fund, and other goals
- **Impulse Spending Detection**: Alerts for unusual spending patterns

## 🛠️ Installation & Setup

### Quick Start
```bash
# Clone or download the project
cd FutureBridge

# Run the startup script (installs dependencies and starts the app)
python start.py
```

### Manual Setup
```bash
# Install requirements
pip install -r requirements.txt

# Start the application
python app.py
```

### Dependencies
- Flask 3.0.3
- Pandas 2.2.2
- Prophet 1.1.5 (for IVP predictions)
- Scikit-learn 1.4.0 (for transaction classification)
- Joblib 1.4.2 (for model persistence)
- Chart.js (loaded via CDN)

## 📁 Project Structure

```
FutureBridge/
├── app.py                 # Main Flask application
├── ivp_predictor.py       # Income Volatility Predictor (Prophet ML)
├── balancer_agent.py      # AI decision engine for auto-save
├── classifier_trainer.py  # Transaction classification training
├── start.py              # Startup script
├── requirements.txt      # Python dependencies
├── templates/            # HTML templates
│   ├── base.html        # Base template with 3-column layout
│   ├── platform.html   # Main dashboard
│   ├── login.html      # Authentication
│   ├── register.html   # User registration
│   ├── onboarding.html # User onboarding
│   ├── savings.html    # Savings management
│   ├── profile.html    # User profile
│   └── admin.html      # Admin panel
├── uploads/             # CSV file uploads
└── *.pkl               # ML model files (auto-generated)
```

## 🎯 Usage

### 1. Registration & Login
- Visit `http://127.0.0.1:5000`
- Register with name, email, age, and password
- Login to access the dashboard

### 2. Onboarding
- Fill out financial information (role, income, goals)
- Upload `transactions_1year.csv` for analysis
- Complete profile setup

### 3. Dashboard Features

#### Column 1: AI Action & Status
- **Financial Health**: Real-time status (Green/Yellow/Red)
- **AI Activity Log**: Recent AI decisions and actions
- **Safe Buffer Status**: Current vs required balance

#### Column 2: Visual Data & Prediction
- **IVP Chart**: 30-day historical + 7-day forecast with volatility ranges
- **Impulse Analysis**: 30-day vs 7-day spending comparison

#### Column 3: Goals & Context
- **FutureBridge Advice**: Dynamic nudges and recommendations
- **Goal Progress**: Rent/Fixed Bills and Emergency Fund tracking
- **Expense Breakdown**: 30-day spending by category (donut chart)

### 4. ML Integration

#### IVP Predictor (`ivp_predictor.py`)
- Uses Prophet time series forecasting
- Analyzes volatile income patterns
- Generates 7-day income forecasts with confidence intervals

#### Balancer Agent (`balancer_agent.py`)
- Calculates realistic current balance from transaction history
- Determines required buffer based on fixed expenses
- Triggers auto-save when balance falls below threshold
- Detects impulse spending spikes

#### Transaction Classifier (`classifier_trainer.py`)
- Trains RandomForest classifier on transaction descriptions
- Automatically categorizes expenses (Food, Transport, Housing, etc.)
- Identifies impulse spending patterns

## 🔧 Configuration

### ML Model Parameters
Edit the configuration in each Python file:

**ivp_predictor.py**:
```python
CSV_FILE = 'transactions_1year.csv'
FUTURE_DAYS = 7
```

**balancer_agent.py**:
```python
TOTAL_GOAL_AMOUNT = 15000.00
IMPULSE_THRESHOLD = 800.00
```

### Database
- Uses SQLite (`futurebridge.db`)
- Auto-creates tables on first run
- Stores users, profiles, and savings ledger

## 📊 CSV Data Format

Your `transactions_1year.csv` should have these columns:
- `date`: Transaction date (YYYY-MM-DD)
- `amount`: Transaction amount
- `type`: "CREDIT" or "DEBIT"
- `description`: Transaction description
- `category`: Expense category (Food, Transport, Housing, etc.)
- `is_volatile_income`: 1 for volatile income, 0 for fixed

## 🚀 Advanced Features

### Auto-Save Logic
- Triggers when balance < required buffer
- Calculates optimal save amount (max 20% of current balance)
- Updates savings ledger automatically

### Risk Assessment
- **Green**: All systems healthy, building security
- **Yellow**: Impulse spending detected, behavioral nudges active
- **Red**: High risk, immediate action needed

### Real-time Updates
- Dashboard refreshes with new ML predictions
- Charts update based on latest transaction data
- Status indicators change dynamically

## 🛡️ Security Features

- Password hashing with Werkzeug
- Session management
- SQL injection protection
- File upload validation

## 📱 Browser Compatibility

- Optimized for desktop (3-column layout)
- Modern browsers with Chart.js support
- Responsive design for different screen sizes

## 🔍 Troubleshooting

### Common Issues

1. **ML Models Not Loading**
   - Ensure `transactions_1year.csv` exists
   - Check that Prophet and scikit-learn are installed
   - Run `python classifier_trainer.py` manually

2. **Charts Not Displaying**
   - Check browser console for JavaScript errors
   - Ensure Chart.js CDN is accessible
   - Verify data is being passed to templates

3. **Database Errors**
   - Delete `futurebridge.db` to reset
   - Check file permissions
   - Ensure SQLite is available

### Debug Mode
The app runs in debug mode by default. Check the console for detailed error messages.

## 🎉 Success!

Your FutureBridge AI Coach is now running! Access it at:
**http://127.0.0.1:5000**

The system will automatically:
- Train ML models on your data
- Generate income forecasts
- Provide intelligent financial coaching
- Track your savings goals

Enjoy your AI-powered financial journey! 🚀💰
