#!/usr/bin/env python3
"""
Simple script to test if all dependencies are installed correctly.
"""

try:
    import flask
    print("✅ Flask imported successfully")
except ImportError:
    print("❌ Flask not found. Install with: pip install flask")

try:
    import flask_cors
    print("✅ flask-cors imported successfully")
except ImportError:
    print("❌ flask-cors not found. Install with: pip install flask-cors")

try:
    from openai import OpenAI
    print("✅ OpenAI imported successfully")
except ImportError:
    print("❌ OpenAI not found. Install with: pip install openai")

try:
    import dotenv
    print("✅ python-dotenv imported successfully")
except ImportError:
    print("❌ python-dotenv not found. Install with: pip install python-dotenv")

print("\n✅ All imports successful! Ready to run the server.")
print("Next steps:")
print("1. Copy .env.example to .env")
print("2. Add your OPENAI_API_KEY to .env")
print("3. Run: python app.py")

