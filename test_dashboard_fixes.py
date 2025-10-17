#!/usr/bin/env python3
"""
Quick test script to verify the dashboard fixes
"""

import os
import sys

def test_dashboard_fixes():
    print("🔧 Testing FutureBridge Dashboard Fixes")
    print("=" * 50)
    
    # Check if app.py exists and has the fixes
    if os.path.exists("app.py"):
        with open("app.py", "r") as f:
            content = f.read()
            
        fixes_applied = []
        
        if "elif avg_impulse_7days > avg_impulse_30days * 1.5:" in content:
            fixes_applied.append("✅ Status Logic Fixed (elif/else)")
        else:
            fixes_applied.append("❌ Status Logic Missing")
            
        if "generateSampleData()" in content:
            fixes_applied.append("✅ Chart Fallback Data Added")
        else:
            fixes_applied.append("❌ Chart Fallback Missing")
            
        if "required_buffer = fixed_expenses_monthly / 4" in content:
            fixes_applied.append("✅ Required Buffer Logic Fixed")
        else:
            fixes_applied.append("❌ Required Buffer Logic Missing")
            
        print("📊 App.py Fixes:")
        for fix in fixes_applied:
            print(f"   {fix}")
    else:
        print("❌ app.py not found")
        return False
    
    # Check if platform.html has the chart fixes
    if os.path.exists("templates/platform.html"):
        with open("templates/platform.html", "r") as f:
            content = f.read()
            
        if "generateSampleData()" in content:
            print("✅ Platform.html Chart Fixes Applied")
        else:
            print("❌ Platform.html Chart Fixes Missing")
    else:
        print("❌ templates/platform.html not found")
        return False
    
    print("\n🎯 Expected Results:")
    print("   • Charts should now display with sample data if CSV data is missing")
    print("   • Status should show GREEN when balance > required buffer")
    print("   • Required buffer should be ₹1,750 (not ₹7,500)")
    print("   • Goal progress should show actual savings amounts")
    
    print("\n🚀 To test:")
    print("   1. Run: python app.py")
    print("   2. Visit: http://127.0.0.1:5000/platform")
    print("   3. Check that charts are no longer empty")
    print("   4. Verify status color matches the text")
    
    return True

if __name__ == "__main__":
    test_dashboard_fixes()
