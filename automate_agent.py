import os
import sys
import io
from dotenv import load_dotenv
from main import JobAgent, send_email

# Windows 환경에서 한글 및 이모지 출력을 위한 UTF-8 설정
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def automate():
    # 1. 환경 변수 로드
    load_dotenv(override=True)
    recipient_email = os.getenv("RECIPIENT_EMAIL")
    
    if not recipient_email:
        print("[Error] .env 파일에 RECIPIENT_EMAIL이 설정되지 않았습니다.")
        return

    print(f"[Start] 자동화 에이전트 가동 시작 (수신: {recipient_email})")

    # 2. 에이전트 초기화 (기본 설정: 전체 IT)
    preferences = {
        'role': '전체 (IT)',
        'tech_stack': '',
        'location': '전체',
        'exp_level': '전체'
    }
    agent = JobAgent(preferences)

    # 3. 데이터 수집 (원티드, 인크루트)
    print("📡 데이터 수집 중...")
    agent.found_jobs.extend(agent.call_tool("search_wanted"))
    agent.found_jobs.extend(agent.call_tool("search_incruit"))

    if not agent.found_jobs:
        print("ℹ️ 수집된 공고가 없습니다.")
        return

    # 4. AI 분석 및 매칭
    print(f"🧠 {len(agent.found_jobs)}개의 공고 분석 중...")
    agent.engine_reasoning_and_matching(list(agent.found_jobs))

    # 5. 리포트 생성
    print("📑 리포트 생성 중...")
    report_content = agent.call_tool("generate_report")

    # 6. 최종 보고서 조립 및 이메일 발송
    print("📧 이메일 발송 중...")
    final_report_text = agent.execute_final_report_assembly(report=report_content)
    
    subject = f"[AI Daily Report] {preferences['role']} 채용 시장 분석 결과"
    success, msg = send_email(recipient_email, subject, final_report_text)
    
    if success:
        print(f"✅ {msg}")
    else:
        print(f"❌ {msg}")

if __name__ == "__main__":
    automate()
