@echo off
cd /d "c:\Users\User\Desktop\AI_Agent"
echo [%date% %time%] Starting AI Job Agent Automation... >> automation_log.txt

:: Python UTF-8 모드 강제 설정 (Windows 인코딩 오류 방지)
set PYTHONUTF8=1

:: Python 실행
python automate_agent.py >> automation_log.txt 2>&1

echo [%date% %time%] Automation Task Completed. >> automation_log.txt
echo ------------------------------------------ >> automation_log.txt
