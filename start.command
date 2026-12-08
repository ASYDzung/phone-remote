#!/bin/bash
# Nhấn đúp file này để chạy Phone Remote
cd "$(dirname "$0")"

if [ ! -d "venv" ]; then
    echo "⏳ Đang cài đặt lần đầu..."
    python3 -m venv venv
    source venv/bin/activate
    pip install flask
else
    source venv/bin/activate
fi

echo ""
echo "📱 Phone Remote — Điều khiển điện thoại từ máy tính"
echo "   Mở trình duyệt: http://localhost:5000"
echo ""
open http://localhost:5000
python3 app.py
