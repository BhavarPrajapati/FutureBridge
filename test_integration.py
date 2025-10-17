#!/usr/bin/env python3
"""
Test script to verify FutureBridge AI Coach integration
"""

import os
import sys

def test_files():
    """Test if all required files exist"""
    required_files = [
        "app.py",
        "app_final_run.py", 
        "ivp_predictor.py",
        "balancer_agent.py",
        "classifier_trainer.py",
        "platform_standalone.html",
        "requirements.txt"
    ]
    
    print("🔍 Checking required files...")
    missing_files = []
    
    for file in required_files:
        if os.path.exists(file):
            print(f"✅ {file}")
        else:
            print(f"❌ {file} - MISSING")
            missing_files.append(file)
    
    return len(missing_files) == 0

def test_imports():
    """Test if Python modules can be imported"""
    print("\n🔍 Testing Python imports...")
    
    try:
        import pandas as pd
        print("✅ pandas")
    except ImportError:
        print("❌ pandas - Install with: pip install pandas")
        return False
    
    try:
        from prophet import Prophet
        print("✅ prophet")
    except ImportError:
        print("❌ prophet - Install with: pip install prophet")
        return False
    
    try:
        import joblib
        print("✅ joblib")
    except ImportError:
        print("❌ joblib - Install with: pip install joblib")
        return False
    
    try:
        from flask import Flask
        print("✅ flask")
    except ImportError:
        print("❌ flask - Install with: pip install flask")
        return False
    
    return True

def test_csv_data():
    """Test if CSV data exists"""
    print("\n🔍 Checking CSV data...")
    
    if os.path.exists("transactions_1year.csv"):
        print("✅ transactions_1year.csv")
        return True
    else:
        print("❌ transactions_1year.csv - MISSING")
        print("   This file is required for ML model training")
        return False

def main():
    print("🚀 FutureBridge AI Coach - Integration Test")
    print("=" * 50)
    
    # Test files
    files_ok = test_files()
    
    # Test imports
    imports_ok = test_imports()
    
    # Test CSV data
    csv_ok = test_csv_data()
    
    print("\n" + "=" * 50)
    print("📊 Test Results:")
    print(f"Files: {'✅ PASS' if files_ok else '❌ FAIL'}")
    print(f"Imports: {'✅ PASS' if imports_ok else '❌ FAIL'}")
    print(f"CSV Data: {'✅ PASS' if csv_ok else '❌ FAIL'}")
    
    if files_ok and imports_ok and csv_ok:
        print("\n🎉 All tests passed! Your FutureBridge AI Coach is ready!")
        print("\n🚀 To start the application:")
        print("   python app_final_run.py")
        print("\n🌐 Then visit: http://127.0.0.1:5000/platform")
    else:
        print("\n⚠️  Some tests failed. Please fix the issues above.")
        if not imports_ok:
            print("\n💡 To install missing packages:")
            print("   pip install -r requirements.txt")

if __name__ == "__main__":
    main()
