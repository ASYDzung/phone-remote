#!/bin/bash
# Double-click this file to run Phone Remote
cd "$(dirname "$0")"

if [ ! -d "venv" ]; then
    echo "⏳ First-time setup..."
    python3 -m venv venv
    source venv/bin/activate
    pip install flask
else
    source venv/bin/activate
fi

echo ""
echo "📱 Phone Remote — Control your phone from your computer"
echo "   Open browser: http://localhost:5000"
echo ""
open http://localhost:5000
python3 app.py
