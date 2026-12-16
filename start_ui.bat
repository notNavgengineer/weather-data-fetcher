@echo off
title Weather Data Fetcher - UI Server
echo Starting Weather UI at http://127.0.0.1:8000/ ...
start "" http://127.0.0.1:8000/
python local_server.py
pause
