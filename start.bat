@echo off
chcp 65001 >nul
pip install -r requirements.txt >nul 2>&1
python main.py
pause
