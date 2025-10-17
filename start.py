#!/usr/bin/env python3
"""
FutureBridge AI Coach - Startup Script
Run this to start the complete AI-powered financial dashboard
"""

import subprocess
import sys
import os

def install_requirements():
    """Install required packages"""
    print("📦 Installing requirements...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Requirements installed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing requirements: {e}")
        return False

def check_files():
    """Check if required files exist"""
    required_files = [
        "app.py",
        "ivp_predictor.py", 
        "balancer_agent.py",
        "classifier_trainer.py",
        "requirements.txt"
    ]
    
    missing_files = []
    for file in required_files:
        if not os.path.exists(file):
            missing_files.append(file)
    
    if missing_files:
        print(f"❌ Missing files: {', '.join(missing_files)}")
        return False
    
    print("✅ All required files found!")
    return True

def main():
    print("🚀 FutureBridge AI Coach - Startup")
    print("=" * 50)
    
    # Check files
    if not check_files():
        print("Please ensure all required files are present.")
        return
    
    # Install requirements
    if not install_requirements():
        print("Please install requirements manually: pip install -r requirements.txt")
        return
    
    print("\n🎯 Starting FutureBridge AI Coach...")
    print("=" * 50)
    
    # Start the Flask app
    try:
        import app
    except Exception as e:
        print(f"❌ Error starting app: {e}")
        print("Try running manually: python app.py")

if __name__ == "__main__":
    main()
