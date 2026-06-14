# 🤖 AI 면접 코치 웹앱 (AI Interview Coach WebApp)

## 📌 프로젝트 개요
본 프로젝트는 기존 8주차에 작성되었던 CLI(터미널) 기반의 AI 면접 코치 프로그램을 현대적인 **Streamlit 프론트엔드**와 고성능 **FastAPI 백엔드** 비동기 아키텍처로 완전히 전환한 모의 면접 교육 플랫폼입니다. 지원자가 이력서를 업로드하면 맞춤형 질문을 추출하고, 실제 면접장과 유사하게 실시간으로 대화를 스트리밍(SSE)하며 피드백과 모니터링 대시보드를 제공하여 구직자의 면접 대응력을 증진합니다.

## 🚀 실행 방법

### 1. 가상환경 활성화 (uv)
```bash
uv venv
source .venv/bin/activate  # Mac/Linux
# Windows 환경: .venv\Scripts\activate
```

### 2. FastAPI 백엔드 실행 (8000번 포트)
```bash
uv run uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

### 3. Streamlit 프론트엔드 실행 (8501번 포트)
```bash
uv run streamlit run frontend/app.py --server.port 8501
```

### 4. 환경 변수 세팅 (.env)
루트 경로에 `.env` 파일을 생성한 뒤 OpenAI 키를 주입합니다. (`.env` 파일은 git에 올리지 않습니다.)

```
OPENAI_API_KEY=your_openai_api_key_here
```

> **백엔드가 꺼져 있을 때**: 사이드바에 "⚠️ 백엔드 서버에 연결할 수 없습니다" 안내 메시지가 표시됩니다.

---

## 🌟 핵심 기능 5개

1. **이력서 파일 기반 질문 추출 자동화**: `.txt` 이력서를 파싱하여 맞춤 타겟팅 질문 빌드 기능 구현.
2. **SSE 기반 대화형 인터페이스**: SSE 스트리밍 통신 파이프라인으로 딜레이 없는 실시간 답변 구현.
3. **UUID 멀티 세션 관리**: 고유 식별자를 매핑하여 유실 없는 세션 생성/전환/삭제 히스토리 구축.
4. **실시간 통계 및 사용량 대시보드**: 누적 토큰 분포 시각화 차트 및 일일 허용량 클리핑 추적 바 탑재.
5. **응답 피드백 및 내보내기**: 개별 AI 답변 정밀 정량 평가 및 마크다운 리포트 변환 다운로드 제공.

---

## 🛠️ 기술 스택

| 영역 | 기술 |
|------|------|
| Language | Python 3.10+ |
| Frontend | Streamlit v1.32+ |
| Backend | FastAPI v0.110+, Uvicorn |
| HTTP Client | HTTPX v0.27+ |
| AI Orchestration | openai-agents v0.17+, OpenAI API |
| Data | Pydantic v2, python-dotenv |

---

## 📅 Day 1~5 완성 과정

| Day | 산출물 | 내용 |
|-----|--------|------|
| Day 1 | `frontend/app.py` | Streamlit 채팅 UI 골격, 면접관 유형 사이드바, `st.write_stream` 연동 |
| Day 2 | `backend/interview_router.py`, `backend/sessions.py` | FastAPI SSE 엔드포인트, Pydantic 스키마, 세션 API + 면접관 유형 전환 |
| Day 3 | `frontend/api_client.py`, `backend/agent_router.py` | httpx SSE 통합 클라이언트, 8주차 멀티에이전트 마운트 |
| Day 4 | `frontend/pages/` | interview.py, resume.py, settings.py 멀티페이지 구조 구축 |
| Day 5 | `frontend/utils.py`, `frontend/report.py` | 로딩/에러/피드백/검색 유틸 공통화, 마크다운 리포트 내보내기 |

---

## ✅ Q9-1 수료 기준 확인

| 기준 | 내용 | 확인 |
|------|------|------|
| ① 동시 실행 | Streamlit 8501 + FastAPI 8000 동시 실행 | ✅ `frontend/app.py` (Streamlit) + `backend/main.py` (FastAPI) 분리 구조, HTTP 통신 |
| ② SSE 면접 대화 | SSE 스트리밍 면접 대화 동작 | ✅ `interview_router.py` SSE 엔드포인트 + `api_client.py` `httpx.stream` + `placeholder.markdown()` |
| ③ 멀티에이전트 또는 이력서 질문 | 멀티에이전트 또는 이력서 기반 질문 1개+ | ✅ `agent_router.py` triage_agent 마운트 + `resume.py` 이력서 업로드 기반 질문 생성 |
| ④ 멀티페이지 앱 | 면접·이력서·설정 멀티페이지 구조 | ✅ `st.navigation` + `pages/interview.py`, `pages/resume.py`, `pages/settings.py` |
| ⑤ UX 완성 | 로딩/에러/피드백/검색 중 2개+ 동작 | ✅ `utils.py`: `render_waiting_state`(로딩), `format_error_message`(에러), `render_feedback_widget`(피드백), `filter_conversations`(검색) |

---

## 🛠️ Day 1 Self 1 트러블 슈팅 (Troubleshooting)

### 📌 이슈: 면접관 유형 선택에 따른 시스템 프롬프트 동적 매핑 에러
* **상황**: Streamlit 사이드바 컴포넌트(`st.sidebar.selectbox`)에서 유저가 선택한 면접관 타이틀(예: "편안한 면접 코치", "기술 면접 코치") 정보를 기반으로, 백엔드(`roles.py`)에 정의된 `INTERVIEW_COACH_PRESETS` 딕셔너리의 내부 데이터 및 동적 시스템 프롬프트를 화면 흐름에 끊김 없이 연결하는 데 어려움이 발생함.
* **원인**: 
  - `INTERVIEW_COACH_PRESETS`의 Key는 영어(`friendly`, `technical` 등)로 되어 있으나 화면에 출력되는 UI 옵션 텍스트는 한글로 노출해야 하는 간극이 있었음.
  - UI 컴포넌트 내부에서 상태(State)가 Rerun될 때마다 선택된 면접관의 Key가 유실되거나, 잘못된 문자열 참조로 인해 `KeyError`가 발생할 위험이 있었음.

### 💡 해결 방식 (Resolution)
1. **딕셔너리 Key 기반 동적 UI 맵핑**: 
   `roles.py` 내부에 `get_interviewer_options()` 헬퍼 함수를 구축하여 프리셋 객체로부터 화면 표시용 라벨을 추출하고, `app.py`에서는 `list(get_interviewer_options().keys())` 형태로 온전한 딕셔너리 구조의 제어권을 유지함.
2. **단방향 데이터 바인딩 연계**:
   사용자가 사이드바 셀렉트박스를 통해 특정 면접관 Key를 변경하면, 해당 컴포넌트가 반환하는 변수인 `selected_role(mode)`을 `handle_user_input(user_input, mode)` 호출 시 즉시 인자로 주입하도록 설계함.
3. **결과**:
   이를 통해 사용자가 대화창에 텍스트를 입력하여 화면이 Rerun되는 시점에도, 사이드바에서 선택했던 면접관의 고유 프롬프트(`get_system_prompt(role_key)`)가 유실되지 않고 안전하게 실시간 피드백 텍스트에 조합되어 출력되는 구조를 완성함.

## 🛠️ Day 1 Self 2 트러블 슈팅 & 핵심 학습 (Troubleshooting & Insights)

### 📌 이슈 1: `st.write_stream` 출력 후 Rerun 시 코치 응답이 휘발되는 현상
* **상황**: 대화창에 답변을 입력하면 실시간으로 단어 단위 스트리밍(`fake_stream_generator`)이 화면에 잘 연출되지만, 이후 다른 조작을 하거나 화면이 새로고침(Rerun)되면 방금 출력된 코치의 말풍선이 통째로 증발함.
* **원인**: `st.write_stream()`은 발전기(Generator)를 소비하며 화면에 단순 '시각적 출력'만 하는 휘발성 컴포넌트이기 때문임. 스트리밍이 끝난 최종 텍스트 결과물을 변수에 할당하여 세션에 보존해 주지 않으면 다음 Rerun 주기 때 유실됨.
* **해결 방식**: 
  `response_text = st.write_stream(...)` 형태로 스트리밍 완료 후의 최종 전체 문자열을 변수에 안전하게 캡처한 뒤, 이를 즉시 대화 기록 리스트(`st.session_state.messages`)에 `append` 하도록 구조를 보완하여 화면 재렌더링 시에도 대화 기록이 온전히 유지되도록 해결함.

### 📌 이슈 2: Streamlit 위젯의 `key` 인자 매커니즘과 변수 제어 오류
* **상황**: 사이드바 면접관 설정 위젯에서 고른 값을 세션 상태(`st.session_state.selected_role`)에 동적으로 반영하고 유지하는 과정에서, 수동 대업 로직과 위젯 선언 순서가 꼬여 기본값 설정이 덮어써지거나 UI 상태가 원치 않게 튀는 현상이 발생할 수 있었음.
* **원인 & 깨달음**:
  1. **초기화 순서의 중요성**: `st.selectbox`가 실행되기 전에 사물함(`st.session_state`)에 기본값을 먼저 찔러 넣어두어야 Streamlit이 최초 빌드 시 해당 값을 읽고 첫 화면을 정상적으로 세팅함.
  2. **`key` 인자의 백업 메커니즘**: `st.selectbox(..., key="selected_role")`에서 `key`에 넘겨주는 값은 단순한 '이름표 문자열'임. 이 이름표를 보고 Streamlit 내부 시스템이 사용자의 조작이 있을 때마다 `st.session_state.selected_role` 사물함 칸에 값을 자동으로 백업해 줌.
  3. **반환 값과 좌변 변수의 독립성**: 좌변에 선언한 `selected_role = st.selectbox(...)` 변수는 사물함과 파이썬 언어 차원에서 자동으로 연결된 것이 아니라, 위젯이 실시간으로 뱉어낸 '유저의 최종 선택값'을 담아두는 독립적인 배달 바구니일 뿐임.

### 💡 최종 해결 코드 구조 (Resolution)
위 플로우와 우선순위를 반영하여, 불필요하게 세션에 수동 대입하던 보일러플레이트 코드를 모두 제거하고 Streamlit 친화적인 정석 구조로 가독성과 안정성을 모두 확보함.

```python
with st.sidebar:
    st.header("면접관 설정")
    
    # 1. 안전하게 최초 1회만 세션 초기 기본값 설정
    if "selected_role" not in st.session_state:
        st.session_state.selected_role = "technical"

    # 2. key 인자를 주입하여 자동 state 백업 활성화 (st.sidebar. 생략 가능)
    selected_role = st.selectbox(
        "면접관 유형", 
        options=list(get_interviewer_options().keys()), 
        key="selected_role"
    )
    
    # 3. 위젯이 실시간으로 반환한 값을 안전하게 라우팅 변수에 매핑
    mode = selected_role
    
    st.radio("todo", ["면접 기록 테스트 파일로 내보내기 st.download_button(day1-self2)"])
```

## 🛠️ Day 2 Self 1 트러블 슈팅 (Troubleshooting)

### 📌 이슈 1: LLM 요청 메시지 구조 설계 시 2차원 리스트 오퍼레이션 에러
* **상황**: `get_history(session_id)`를 통해 받아온 기존 대화 목록 배열(`history`)을 OpenAI 챗 컴플리션의 `messages` 페이로드에 합쳐서 요청하려 할 때, 백엔드 엔진 스키마 포맷 에러가 발생하며 호출이 거부됨.
* **원인**: `messages=[history, {"role": "system", ...}]` 형태로 구성할 경우 리스트 내부에 또 다른 리스트가 중첩된 2차원 배열 구조(`[ [{}, {}], {} ]`)가 되기 때문에 OpenAI API 스펙 요구사항(1차원 객체 리스트 구조)과 충돌함.
* **해결 방식**: 파이썬의 언팩 연산자 `*`를 사용해 `[*history, {"role": "user", ...}]` 구조로 유연하게 풀어헤쳐 하나의 플랫(Flat)한 1차원 리스트 파이프라인으로 병합하여 전송함으로써 해결함.

### 📌 이슈 2: 예외 조건 및 라우팅 주소 오타로 인한 클라이언트 연결 실패
* **상황**: Swagger 문서 검증 과정 및 세션 라우팅 요청 테스트 중 `/interview/stream` 경로가 404 에러를 반환하고, 역할군 업데이트 시 유효한 조건임에도 400 배드 리퀘스트 에러가 연달아 터짐.
* **원인**: 
  - 엔드포인트 장식자에 `@router.post("/stram")` 패턴의 타이핑 오타가 스며들어 라우팅 테이블 맵핑이 꼬였음.
  - 조건문 가동 시 유효 역량을 검증하는 파트에서 `if body.role in ALLOWED_ROLES:` 처럼 포함되어 있을 때 차단 예외를 던지도록 비즈니스 로직 연산자가 반대로 구현되어 있었음.
* **해결 방식**: 경로 스펠링 디버깅 및 예외 처리 구문을 `not in` 연산 구조로 뒤집어 정정함으로써, 정상적인 스키마 필터링 및 안정적인 스트리밍 수신 상태를 확보함.

## 🛠️ Day 3 트러블 슈팅 & 핵심 학습 (Troubleshooting & Insights)

### 📌 이슈 1: 멀티페이지 구조 전환 후 페이지 간 st.session_state 공유 유실 및 초기화 현상
상황: `pages/` 디렉토리를 생성하여 면접창(interview.py), 이력서 분석창(resume.py), 대시보드 및 설정창(settings.py)으로 멀티페이지 라우팅을 구현함. 그러나 설정창에서 면접관 옵션(selected_role)이나 API 모델을 변경한 뒤, 면접 탭으로 돌아오면 설정 정보가 기본값으로 강제 리셋되거나 유실되는 현상이 발생함.

원인: Streamlit은 페이지가 스위칭될 때마다 스크립트 전체를 처음부터 새로 실행(Rerun)함. 이때 각 페이지 상단에서 `st.session_state.settings = {}`와 같은 선언을 수동으로 반복하거나, 안전한 방어 로직 없이 상태를 참조하면서 메모리 컨텍스트 초기화가 발생했기 때문임.

해결 방식:
메인 진입점(app.py) 또는 공통 레이아웃 초입에 전역 상태 안전 가동 함수(`ensure_session_state()`)를 배치함. `if "settings" not in st.session_state:` 구문을 통해 최초 1회만 초기화되도록 격리하고, 타 페이지에서는 별도 초기화 없이 `st.session_state.settings.get()`으로 단방향 참조하도록 통일하여 페이지 간 상태 정밀 동기화를 성공함.

### 📌 이슈 2: 페이지 전환 시 백엔드 HTTP 클라이언트 인스턴스 반복 생성으로 인한 리소스 낭비
상황: 각 독립된 페이지 스크립트 내부에서 백엔드 API 요청을 보낼 때마다 `client = httpx.Client()`를 매번 선언하여 호출함. 페이지를 수시로 오가는 멀티페이지 UX 특성상, 불필요한 소켓 커넥션이 폭증하고 대기 시간이 길어지는 병목 현상이 목격됨.

원인: 컨텍스트 매니저를 각 파일 하드코딩 형태로 오남용하여 호스트 서버와의 커넥션 풀(Connection Pool)이 재사용되지 못하고 매번 폐기 및 핸드셰이킹을 반복하는 비효율이 발생함.

해결 방식:
공통 모듈이나 세션 저장소에 단일 싱글톤 형태의 클라이언트 바인딩 구조를 구상하거나, 글로벌 팩토리 함수를 구축하여 소켓 자원을 효율적으로 관리하도록 구조화함.

## 🛠️ Day 4 트러블 슈팅 & 핵심 학습 (Troubleshooting & Insights)

### 📌 이슈 1: 이력서 파일 업로드 시 파일 포인터 증발 및 UnicodeDecodeError 발생
상황: `st.file_uploader`를 통해 지원자의 `.txt` 이력서 파일을 업로드받아 `read_resume_text()` 함수로 가동하려 했으나, 최초 화면 렌더링 이후 함수 내부에서 파일 스트림을 읽을 때 비어 있는 문자열을 반환하거나 특정 확장자에서 인코딩 에러가 터지며 앱이 다운됨.

원인:
- Streamlit 위젯이 반환하는 파일 객체는 일종의 스트림(Stream)이므로, 한 번 `.read()` 연산이 끝나면 내부 파일 포인터가 파일의 맨 끝(EOF)으로 이동함.
- 시스템 인코딩 환경에 따라 EUC-KR 또는 ANSI로 작성된 자소서 텍스트 파일이 들어올 경우 `decode("utf-8")` 파이프라인에서 예외를 던짐.

해결 방식:
`read_resume_text` 핸들러 내부에 `try-except UnicodeDecodeError` 예외 분리 구문을 명시하여 명확한 가이드 에러 위젯(`st.error`)을 띄우도록 방어함. 아울러 파일 스트림을 읽은 직후 `uploaded_file.seek(0)` 오퍼레이션을 강제 수행하여 파일 포인터의 위치를 원점으로 초기화함.

### 📌 이슈 2: Function Calling 결과 데이터 렌더링 시 대용량 JSON으로 인한 UI 가독성 저하
상황: 이력서 기반 면접 질문 생성 기능 작동 시, LLM이 도구 호출(Tool Calls)을 수행한 백엔드 JSON 원문 페이로드가 화면에 그대로 노출되어 일반 지원자가 보기에 가독성이 극도로 떨어지고 화면 레이아웃이 깨지는 UX 결함이 발견됨.

해결 방식:
`render_function_call_result()` 전용 컴포넌트 함수를 수립함. 유저가 핵심적으로 보아야 하는 면접 문항 리스트는 `st.subheader`와 `st.markdown`을 조합해 가시성을 높이고, 개발자 검증용 Function Calling 메타 데이터 원문은 `st.expander("🛠️ Function Calling 확인 데이터", expanded=False)` 내부에 격리하여 `st.json`으로 축소 배치함.

## 🛠️ Day 5 트러블 슈팅 & 핵심 학습 (Troubleshooting & Insights)

### 📌 이슈 1: 스트리밍 응답 구현 시 루프 내부 st.empty() 오남용으로 인한 출력 중복·파편화
상황: 백엔드 수신 토큰을 실시간으로 화면에 누적 표출하는 `render_streaming_answer()` 스트리머 가동 중, 글자가 한 자씩 찍힐 때마다 말풍선 레이아웃이 아래로 계속 복제 생성되거나 이전 단어가 분산되어 화면을 뒤덮는 심각한 렌더링 버그가 발생함.

원인: 스트리밍 토큰을 소비하는 `for token in tokens:` 루프 내부에서 `placeholder = st.empty()`를 매번 호출했기 때문임. 루프가 돌 때마다 새로운 출력 캔버스가 무한히 생성되면서 기존 컨텐트가 덮어써지지 못하고 파편화됨.

해결 방식:
`placeholder = st.empty()` 선언부를 루프 바깥(상단)에 단 한 번만 선언하도록 격리함. 루프 내부에서는 오직 `placeholder.markdown(answer + "▌")` 덮어쓰기 연산만 수행하게 구조를 변경하여 단일 컨테이너 안에서 글자가 물 흐르듯 타이핑되는 스트리밍 UX를 완성함.

### 📌 이슈 2: 피드백 위젯 (st.feedback) 연동 시 싫어요(0) 평가 데이터 유실 에러
상황: 각 AI 면접관의 답변 옆에 배치한 추천/비추천 엄지 피드백 시스템에서, 유저가 '좋아요'를 누르면 백엔드로 전송이 잘 되지만, '아쉬워요(싫어요)'를 누르면 상태 변경을 감지하지 못하거나 아예 요청 파이프라인이 먹통이 됨.

원인: `st.feedback("thumbs")` 위젯은 싫어요 선택 시 정수 `0`, 좋아요 선택 시 정수 `1`을 반환함. 조건문을 `if feedback_value:` 형태로만 작성하면, 싫어요인 `0`이 파이썬 내부에서 `False`로 취급되어 전송 블록 진입 자체가 차단되는 결함이 존재했음.

해결 방식:
평가 구문을 `if feedback_value is not None:` 구조로 엄격하게 수정함. `None`만 명확하게 걸러내고, `0`이라는 정수 값은 유효한 피드백 데이터로 인식하도록 예외 조건을 정정함.

### 📌 이슈 3: st.progress 제어 시 상한선 스펙 초과로 인한 앱 크래시(Crash)
상황: 일일 API 토큰 사용량 한도 대비 현재 소진율을 대시보드에 `st.progress`로 시각화하는 과정에서, 특정 헤비 유저 세션이 가동될 때 `ValueError: Progress value must be between 0.0 and 1.0` 에러를 뿜으며 화면 전체가 먹통이 됨.

원인: `st.progress()` 위젯은 오직 `0.0`부터 `1.0` 사이의 부동 소수점만 인자로 수용하는 엄격한 제약 스펙을 가졌기 때문임.

해결 방식:
`ratio = min(float(usage_summary.get("daily_limit_ratio", 0.0)), 1.0)` 형태로 래핑하여, 한도가 초과하더라도 유연하게 `1.0`으로 상한선을 절삭 제어함으로써 어떠한 오버플로우 상황에서도 프론트엔드 엔진이 크래시되지 않는 내결함성을 확보함.
