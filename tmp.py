import streamlit as st
import random
import time
import os
import requests
import feedparser
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Load Environment Variables
load_dotenv(override=True)

# --- Page Configuration ---
st.set_page_config(
    page_title="Generative AI Job Agent V23",
    page_icon="🤖",
    layout="wide",
)

# --- Custom CSS 로드 ---
def load_css():
    """assets 폴더에 있는 CSS 파일을 로드하여 UI 스타일을 적용합니다."""
    css_path = os.path.join("assets", "style.css")
    try:
        if os.path.exists(css_path):
            with open(css_path, "r", encoding="utf-8") as f:
                st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except Exception:
        pass

# --- AI Job Agent Class (Refined Search Logic) ---
# =================================================================
# --- 에이전트 아키텍처: 내부 엔진 및 도구(Tools) 정의 ---
# =================================================================
# 이 클래스는 자율형 AI 에이전트의 핵심 로직을 담고 있습니다.
# 도구(Tools), 추론 엔진(Brain), 실행 액션(Action)으로 구분됩니다.

class JobAgent:
    def __init__(self, preferences):
        # [설정] 사용자의 희망 조건 및 API 클라이언트 초기화
        self.preferences = preferences
        self.found_jobs = []
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.model = "gpt-4.1-mini"
        self.logs = [] # 에이전트의 활동 기록을 저장할 리스트
        
        # [도구 레지스트리 (Tool Registry)]
        # 에이전트가 사용할 수 있는 도구들을 리스트/딕셔너리 형태로 관리합니다.
        # 이 방식은 LangChain 등의 프레임워크에서 사용하는 표준적인 에이전트 설계 패턴입니다.
        self.tool_registry = {
            "search_wanted": {
                "func": self.tool_search_wanted,
                "description": "원티드 API에서 공고를 검색하는 도구"
            },
            "search_incruit": {
                "func": self.tool_search_incruit,
                "description": "인크루트 RSS에서 공고를 검색하는 도구"
            },
            "generate_report": {
                "func": self.tool_generate_market_report,
                "description": "시장 분석 리포트를 생성하는 도구"
            }
        }
        
        # 각 채용 플랫폼별 직무 카테고리 매핑 데이터
        self.WANTED_TAG_MAP = {
            "전체 (IT)": 518, "서버/백엔드": 873, "프론트엔드": 669, "웹 풀스택": 872,
            "안드로이드/iOS": 677, "데이터/AI/ML": 838, "DevOps/인프라": 844,
            "임베디드": 895, "기타": 518
        }
        self.INCRUIT_RSS_BASE = "https://www.incruit.com/rss/job.asp"

    def call_tool(self, tool_name, *args, **kwargs):
        """[도구 실행기] 레지스트리에서 도구를 찾아 실행합니다."""
        # 생각: "에이전트에게 부여된 도구 상자(tool_registry)에서 필요한 도구를 꺼내 써야겠다."
        if tool_name not in self.tool_registry:
            self.log_action("❌", f"도구 '{tool_name}'을(를) 찾을 수 없습니다.")
            return None
            
        tool = self.tool_registry[tool_name]
        self.log_action("🛠️", f"도구 호출: [{tool_name}] - {tool['description']}")
        
        # 행동: 실제 등록된 함수를 호출
        return tool["func"](*args, **kwargs)

    def log_action(self, type_icon, message):
        """[에이전트 로그] 에이전트의 내부 활동을 기록하고 콘솔에 출력합니다."""
        entry = f"{type_icon} {message}"
        self.logs.append(entry)
        print(entry)

    # --- 에이전트 도구(AGENT TOOLS): 데이터 수집 단계 ---

    def tool_search_incruit(self):
        """[도구] 인크루트 RSS 피드를 통해 구인 정보를 수집합니다."""
        # 생각: "인크루트의 IT/인터넷 직군 RSS 소스를 호출하여 데이터 커버리지를 넓혀야겠다."
        occ_codes = ["120", "150"]
        all_jobs = []
        seen_links = set()
        
        # IT 관련 키워드 정의 (필터링용)
        it_keywords = ["개발", "sw", "it", "소프트웨어", "프로그래머", "엔지니어", "프론트", "백엔드", "시스템", "웹", "앱", "보안", "데이터", "클라우드", "인프라"]
        
        # 행동: 인크루트 RSS 도구 호출 및 데이터 파싱
        for code in occ_codes:
            url = f"{self.INCRUIT_RSS_BASE}?occ1={code}"
            self.log_action("🔍", f"도구 [SearchIncruit] 사용 중... (카테고리 코드: {code})")
            try:
                response = requests.get(url, timeout=10)
                if response.status_code != 200: continue
                
                # 관찰: 수집된 원본 XML 데이터를 구조화된 객체로 변환
                soup = BeautifulSoup(response.content, "xml")
                items = soup.find_all("item")
                
                for item in items[:20]:
                    link = item.link.text if item.link else ""
                    if link in seen_links: continue
                    
                    full_title = item.title.text if item.title else ""
                    title_lower = full_title.lower()
                    
                    # 기술 스택 및 IT 직군 여부 확인
                    tech_match = self.preferences['tech_stack'].lower() in title_lower if self.preferences['tech_stack'] else True
                    is_it_job = any(k in title_lower for k in it_keywords)
                    
                    if (is_it_job and tech_match) or self.preferences['role'] != "전체 (IT)":
                        # Try to extract location from title if possible (e.g. "[서울] ...")
                        extracted_loc = "전국"
                        company_name = "Incruit Verified"
                        job_title = full_title
                        
                        if '[' in full_title and ']' in full_title:
                            # Usually format is [Company] [Location] Title or [Location] [Company] Title
                            parts = full_title.split(']')
                            # Heuristic: First part is usually company, second is often location or part of title
                            company_candidate = parts[0].replace('[', '').strip()
                            
                            # Check if any part looks like a location
                            for part in parts:
                                clean_part = part.replace('[', '').strip()
                                if any(city in clean_part for city in ["서울", "경기", "인천", "부산", "대구", "광주", "대전", "울산", "세종", "강원", "경남", "경북", "전남", "전북", "충남", "충북", "제주"]):
                                    extracted_loc = clean_part.split('/')[0].strip()
                                    break
                            
                            company_name = company_candidate
                            job_title = parts[-1].strip() if len(parts) > 1 else full_title

                        all_jobs.append({
                            "site": "Incruit",
                            "company": company_name,
                            "title": job_title,
                            "location": extracted_loc,
                            "link": link,
                            "desc": item.description.text if item.description else full_title,
                            "skills": [self.preferences['tech_stack']]
                        })
                        seen_links.add(link)
            except Exception as e:
                pass
        
        return all_jobs

    def tool_search_wanted(self):
        """[도구] 원티드 API를 사용하여 실시간 개발자 공고를 수집합니다."""
        # 생각: "기술 기업들이 선호하는 원티드 플랫폼의 API 도구를 사용하여 정밀한 데이터를 가져와야겠다."
        tag_id = self.WANTED_TAG_MAP.get(self.preferences['role'], 518)
        api_url = "https://www.wanted.co.kr/api/v4/jobs"
        params = {"country": "kr", "tag_type_ids": tag_id, "job_sort": "job.latest_order", "locations": "all", "years": -1, "limit": 20}
        headers = {"User-Agent": "Mozilla/5.0", "Referer": f"https://www.wanted.co.kr/wdlist/{tag_id}"}
        
        # 행동: API 엔드포인트에 요청 전송
        try:
            self.log_action("🔍", "도구 [SearchWanted] API 연동 명령 실행 중...")
            response = requests.get(api_url, params=params, headers=headers)
            # 관찰: API 응답 상태를 확인하고 JSON 데이터를 파싱
            if response.status_code == 200:
                data = response.json()
                raw_jobs = data.get('data', [])
                jobs = []
                for j in raw_jobs:
                    # Filter by tech stack keyword
                    if self.preferences['tech_stack'].lower() in j['position'].lower() or self.preferences['role'] == "전체 (IT)":
                        jobs.append({
                            "site": "Wanted",
                            "company": j['company']['name'],
                            "title": j['position'],
                            "location": j['address']['location'],
                            "link": f"https://www.wanted.co.kr/wd/{j['id']}",
                            "desc": f"{j['position']} at {j['company']['name']}",
                            "skills": [self.preferences['tech_stack']]
                        })

                return jobs
            return []
        except Exception: return []

    # --- 에이전트 추론 엔진 (AGENT REASONING ENGINE): 지능적 판단 단계 ---

    def engine_reasoning_and_matching(self, jobs):
        """[두뇌] LLM 추론을 통해 공고와 프로필의 적합성을 분석합니다."""
        # 생각: "수집된 원본 데이터에는 노이즈가 섞여 있을 수 있다. LLM을 사용하여 사용자의 기술 스택 및 경력과 진짜 매칭되는지 판단해야겠다."
        matches = []
        
        def analyze_job(job):
            # 생각: "이 공고의 상세 내용을 읽고 분석 점수(Score)와 근거(Insight)를 도출하자."
            try:
                prompt = f"""
                Analyze this job match:
                
                Profile: {self.preferences['role']} | {self.preferences['tech_stack']} | {self.preferences['location']} | {self.preferences['exp_level']}
                Job: {job['title']} at {job['company']}
                Desc: {job['desc'][:500]}...
                
                Goal:
                1. IT/SW Suitability: Is this a Software/IT role?
                2. Target Match: Does it align with the profile's role, stack, location, and exp?
                
                Return JSON:
                {{
                  "score": (0-100),
                  "reason": "Korean explanation (Professional '~합니다/입니다' tone)",
                  "verdict": "Short professional summary (e.g. IT/SW 직군 적합)"
                }}
                """
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    response_format={"type": "json_object"}
                )
                import json
                res = json.loads(response.choices[0].message.content)
                if res['score'] >= 50:
                    # Experience classification (heuristic + AI)
                    exp_type = "경력무관"
                    title_lower = job['title'].lower()
                    if any(k in title_lower for k in ["신입", "intern", "인턴"]):
                        exp_type = "신입"
                    elif any(k in title_lower for k in ["경력", "senior", "시니어", "lead"]):
                        exp_type = "경력"
                    
                    matches.append({
                        **job, 
                        "score": res['score'], 
                        "insight": res['reason'], 
                        "verdict": res['verdict'],
                        "exp_type": exp_type
                    })
            except Exception as e:
                pass

        # Parallel Execution (Max 10 workers for speed/stability balance)
        self.log_action("🧠", f"추론 엔진 가동: {len(jobs)}개의 공고를 병렬 분석합니다.")
        with ThreadPoolExecutor(max_workers=10) as executor:
            executor.map(analyze_job, jobs)
        
        self.log_action("✅", "모든 공고 분석 및 매칭 점수 산출 완료.")
        self.found_jobs = sorted(matches, key=lambda x: x['score'], reverse=True)

    # --- 에이전트 실행 액션 (AGENT EXECUTIVE ACTIONS): 결과물 생성 및 전달 ---

    def tool_generate_market_report(self):
        """[도구] 수집된 통계를 기반으로 시장 분석 리포트를 생성합니다."""
        # 생각: "수집된 다량의 데이터를 사용자가 한눈에 보기 좋게 통계화하고, AI의 시각에서 전략적 조언을 덧붙인 리포트를 만들자."
        if not self.found_jobs:
            return "분석된 공고가 없어 보고서를 생성할 수 없습니다."
            
        try:
            self.log_action("📑", "도구 [ReportGenerator] 가동: 통계 요약 및 시장 인사이트 도출 중...")
            # 데이터 집계 (Aggregation)
            total_count = len(self.found_jobs)
            
            # Regional aggregation
            locations = []
            for j in self.found_jobs:
                loc_raw = j['location'].split()[0] if j['location'] else "기타"
                # Standardize common regions
                loc_std = "기타"
                for city in ["서울", "경기", "인천", "부산", "대구", "광주", "대전", "울산", "세종", "강원", "경남", "경북", "전남", "전북", "충남", "충북", "제주"]:
                    if city in loc_raw:
                        loc_std = city
                        break
                if loc_std == "기타" and ("원격" in loc_raw or "Remote" in loc_raw):
                    loc_std = "원격"
                elif loc_std == "기타" and "전국" in loc_raw:
                    loc_std = "전국"
                    
                locations.append(loc_std)
            
            loc_counts = {loc: locations.count(loc) for loc in set(locations)}
            sorted_locs = sorted(loc_counts.items(), key=lambda x: x[1], reverse=True)
            
            # Experience aggregation
            exp_counts = {"신입": 0, "경력": 0, "경력무관": 0}
            for j in self.found_jobs:
                etype = j.get('exp_type', "경력무관")
                exp_counts[etype] += 1
            
            newcomer_cnt = exp_counts["신입"]
            senior_cnt = exp_counts["경력"]
            any_cnt = exp_counts["경력무관"]
            
            # Formatting top matches for AI context (optional but helpful for the advice part)
            top_matches = "\n".join([f"- {j['company']}: {j['title']} ({j['score']}%)" for j in self.found_jobs[:3]])
            
            prompt = f"""
            작성 가이드: 지원자 맞춤형 정밀 커리어 보고서 (Markdown 형식으로 작성하되, 코드 블록(```)으로 감싸지 마세요)
            
            [통계 정보]
            1. 총 채용 공고 건수: {total_count}건
            2. 지역별 분포:
            {chr(10).join([f" - {l}: {c}건" for l, c in sorted_locs])}
            3. 신입 / 경력 비율 및 건수:
             - 신입: {newcomer_cnt}건
             - 경력: {senior_cnt}건
             - 경력무관: {any_cnt}건
             (비율: 신입 {round(newcomer_cnt/total_count*100)}% / 경력 {round(senior_cnt/total_count*100)}% / 무관 {round(any_cnt/total_count*100)}%)
            
            [매칭 샘플]
            {top_matches}
            
            [지시사항]
            위 통계 정보를 기반으로 아주 깔끔하고 전문적인 디자인의 마크다운 보고서를 작성하십시오.
            **중요: 결과물 전체를 ```markdown 또는 ``` 등으로 감싸지 말고 순수 마크다운 내용만 출력하세요.**
            
            내용 구성:
            - 헤더: 📋 AI 커리어 맞춤 보고서
            - 섹션 1: 📊 채용 시장 현황 요약 (총 건수 및 지역 분포 포함)
            - 섹션 2: ⚖️ 신입/경력 수요 분석 (비율 및 특징)
            - 섹션 3: 💡 전략적 취업 조언 (지원자를 위한 3-4가지 구체적 제언)
            
            톤앤매너: 전문적, 객관적, 신뢰성 있는 '~합니다'체.
            """
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}]
            )
            content = response.choices[0].message.content
            
            # Additional Cleanup: Strip code block wrappers if AI ignores the instruction
            if content.strip().startswith("```"):
                lines = content.strip().splitlines()
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                content = "\n".join(lines).strip()
                
            return content
        except Exception as e:
            return f"보고서 생성 중 오류 발생: {str(e)}"

    def execute_final_report_assembly(self):
        """[액션] AI 분석과 공고 리스트를 결합하여 최종 사용자 보고서를 조립합니다."""
        # 생각: "사용자가 메일로 받아볼 수 있도록 AI 리포트와 실제 공고 링크들을 깔끔한 마운다운 형태로 통합해야겠다."
        ai_report = st.session_state.report if st.session_state.report else self.tool_generate_market_report()
        
        job_list_md = "\n\n### 📑 주요 매칭 공고 리스트\n"
        # Sort by score descending
        sorted_jobs = sorted(self.found_jobs, key=lambda x: x['score'], reverse=True)
        
        for i, job in enumerate(sorted_jobs[:15], 1):
            job_list_md += f"{i}. **[{job['company']}]** {job['title']} (Match: {job['score']}%)\n"
            job_list_md += f"   - [공고 확인하기]({job['link']})\n"
            
        final_report = f"{ai_report}\n\n---\n{job_list_md}"
        return final_report

def send_email(to_email, subject, body):
    """Sends an email using Gmail SMTP."""
    smtp_user = os.getenv("EMAIL_USER")
    smtp_pass = os.getenv("EMAIL_PASS")
    
    if not smtp_user or not smtp_pass:
        return False, ".env 파일에 EMAIL_USER와 EMAIL_PASS(앱 비밀번호)가 설정되어 있지 않습니다."
    
    try:
        msg = MIMEMultipart()
        msg['From'] = smtp_user
        msg['To'] = to_email
        msg['Subject'] = subject
        
        msg.attach(MIMEText(body, 'plain'))
        
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)
            
        return True, "이메일이 발송되었습니다."
    except Exception as e:
        return False, f"이메일 발송 중 오류 발생: {str(e)}"

# --- UI Components ---
def render_job_card(job):
    badge_class = f"badge-{job['site'].lower()}"
    st.markdown(f"""
        <div class="job-card">
            <div style="display: flex; justify-content: space-between;">
                <div>
                    <span class="site-badge {badge_class}">{job['site']}</span>
                    <span class="match-score">Match: {job['score']}%</span>
                    <h3 style="margin: 8px 0;"><a href="{job['link']}" target="_blank" style="text-decoration:none; color:inherit;">{job['title']} 🔗</a></h3>
                    <p style="color: #94a3b8; margin: 4px 0;"><b>{job['company']}</b> | {job['location']}</p>
                </div>
            </div>
            <div class="ai-insight">
                💡 <b>AI Verdict:</b> <span style="color:#60a5fa;">{job.get('verdict', '')}</span><hr style="opacity:0.2; margin:8px 0;">
                <div style="font-size: 0.9rem;">{job['insight']}</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

def main():
    load_css()
    
    with st.sidebar:
        st.header("🏢 Professional Profiler")
        job_role = st.selectbox("희망 직무 (Role Category)", [
            "전체 (IT)", "서버/백엔드", "프론트엔드", "웹 풀스택", 
            "안드로이드/iOS", "데이터/AI/ML", "DevOps/인프라", "임베디드", "기타"
        ], index=1)
        
        tech_input = st.text_input("상세 기술/키워드 (예: Python, React)")
        
        # Expanded list of 17 metropolitan cities and provinces
        locations = [
            "전체", "서울", "경기", "인천", "부산", "대구", "광주", "대전", 
            "울산", "세종", "강원", "경남", "경북", "전남", "전북", "충남", "충북", "제주", "원격"
        ]
        loc_input = st.selectbox("희망 지역 (Target Location)", locations, index=0)
        
        # Categorical experience selection
        exp_options = ["전체", "신입", "경력(5년 미만)", "경력(5년 이상)"]
        exp_input = st.selectbox("경력 구분 (Experience)", exp_options, index=0)
        
        st.divider()
        sources = st.multiselect("데이터 소스", ["원티드 (Wanted)", "인크루트 (Incruit)"], default=["원티드 (Wanted)", "인크루트 (Incruit)"])
        analyze_btn = st.button("🚀 AI 에이전트 분석 가동", use_container_width=True)

    st.title("🤖 AI Job Agent V23: Strategic Market Insight")
    st.markdown(f"**직무 카테고리 최적화**: '{job_role}'에 특화된 실시간 마켓 데이터를 수집하고 분석합니다.")

    # --- Session State Initialization ---
    if 'agent' not in st.session_state:
        st.session_state.agent = None
    if 'report' not in st.session_state:
        st.session_state.report = None
    if 'analysis_active' not in st.session_state:
        st.session_state.analysis_active = False

    if analyze_btn:
        if not sources:
            st.error("데이터 소스를 선택해주세요.")
            return

        st.session_state.agent = JobAgent({'role': job_role, 'tech_stack': tech_input, 'location': loc_input, 'exp_level': exp_input})
        st.session_state.report = None
        st.session_state.analysis_active = True
        st.rerun() # Ensure state is updated before starting

    if st.session_state.analysis_active and st.session_state.agent:
        agent = st.session_state.agent
        
        # 1. 데이터 수집 단계 (Tools 호출)
        if not agent.found_jobs and not st.session_state.get('fetching_done'):
            with st.status("🤖 에이전트가 도구를 사용하여 정보를 수집하고 있습니다...", expanded=True) as status:
                st.write("📡 **Agent Task**: 외부 데이터 수집 (External Data Acquisition)")
                agent.log_action("📡", "에이전트 시스템 초기화 및 데이터 소스 연결 중...")
                
                if "원티드 (Wanted)" in sources:
                    agent.found_jobs.extend(agent.call_tool("search_wanted"))
                    st.write("✅ Wanted [API_Tool] 실행 완료")
                if "인크루트 (Incruit)" in sources:
                    agent.found_jobs.extend(agent.call_tool("search_incruit"))
                    st.write("✅ Incruit [RSS_Tool] 실행 완료")
                
                status.update(label="📡 데이터 수집 단계 완료 (Tools Execution Done)", state="complete", expanded=False)
            
            st.session_state.fetching_done = True
            st.rerun()

        # 2. 인지적 분석 단계 (Brain 가동)
        if st.session_state.get('fetching_done') and not st.session_state.get('reasoning_done'):
            with st.status(f"🧠 {len(agent.found_jobs)}개의 공고를 대상으로 정밀 분석 엔진을 가동합니다...", expanded=True) as status:
                st.write("🧠 **Agent Task**: 핵심 추론 엔진 가동 (Core Reasoning Engine)")
                if agent.found_jobs:
                    agent.engine_reasoning_and_matching(list(agent.found_jobs))
                
                # 에이전트의 최신 로그 3개 출력
                for log in agent.logs[-3:]:
                    st.write(log)
                
                status.update(label="🧠 인지적 분석 완료 (Reasoning Engine Done)", state="complete", expanded=False)
            
            st.session_state.reasoning_done = True
            st.rerun()

        # 3. 리포트 생성 단계 (Output 합성)
        if st.session_state.get('reasoning_done') and not st.session_state.report:
            with st.status("📑 최종 분석 및 커리어 리포트 작성 중...", expanded=True) as status:
                st.write("📑 **Agent Task**: 시장 인사이트 합성 (Market Insight Synthesis)")
                st.session_state.report = agent.call_tool("generate_report")
                
                st.write("✅ 전략적 인사이트 도출 및 보고서 작성 완료")
                status.update(label="📑 리포트 생성 완료 (Output Synthesis Done)", state="complete", expanded=False)
            
            # 상태 초기화
            st.session_state.analysis_active = False
            st.session_state.fetching_done = False
            st.session_state.reasoning_done = False
            st.rerun()

    # --- Persistent Display Area (Results only) ---
    if st.session_state.agent and not st.session_state.analysis_active:
        agent = st.session_state.agent
        st.divider()
        col1, col2 = st.columns([2, 1])
        with col1:
            st.subheader(f"📊 정밀 분석 결과 ({len(agent.found_jobs)})")
            for job in agent.found_jobs: render_job_card(job)
        with col2:
            st.subheader("📋 AI 커리어 맞춤 보고서")
            if st.session_state.report:
                report = st.session_state.report
                st.markdown(f'<div style="background: rgba(30, 41, 59, 0.5); padding: 20px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.1); font-size: 0.95rem;">{report}</div>', unsafe_allow_html=True)
                
                st.divider()
                st.subheader("📧 이메일로 결과 받기")
                email_target = st.text_input("수신 이메일 주소", placeholder="example@gmail.com")
                if st.button("🚀 최종 보고서 메일 발송", use_container_width=True):
                    if not email_target:
                        st.warning("이메일 주소를 입력해주세요.")
                    elif "@" not in email_target:
                        st.error("올바른 이메일 형식이 아닙니다.")
                    else:
                        with st.spinner("메일 발송 중..."):
                            final_report_text = agent.execute_final_report_assembly()
                            success, msg = send_email(
                                email_target, 
                                f"[AI Job Agent] {agent.preferences['role']} 맞춤 커리어 리포트", 
                                final_report_text
                            )
                            if success:
                                st.success(msg)
                            else:
                                st.error(msg)
                
                st.download_button("Download Report (MD)", report, file_name="career_report.md")
            elif agent.found_jobs:
                st.info("지원되는 공고가 있으나 보고서가 아직 생성되지 않았습니다.")

if __name__ == "__main__":
    main()
