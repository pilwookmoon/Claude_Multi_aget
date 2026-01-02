# Multi-Agent System

Python 기반의 다중 에이전트 연계 시스템입니다. Claude API 및 Ollama를 활용하여 복잡한 작업을 여러 에이전트가 협력하여 처리합니다.

## 주요 기능

### 1. 다양한 Agent 타입
- **ClaudeAgent**: Claude API를 사용하는 LLM 에이전트
- **OllamaAgent**: GCP 환경의 Ollama를 사용하는 LLM 에이전트
- **JsonProcessorAgent**: JSON 데이터 처리 및 변환
- **SummarizerAgent**: LLM을 활용한 데이터 요약 및 재구성
- **OrchestratorAgent**: 전체 맥락 관리 및 에이전트 조율

### 2. 워크플로우 패턴
- **Simple**: 단일 에이전트 실행
- **Pipeline**: 순차적 에이전트 체이닝
- **Parallel**: 병렬 에이전트 실행 및 결과 통합
- **Summarize & Restructure**: LLM 처리 후 요약/재구성

### 3. 컨텍스트 관리
- Orchestrator가 전체 세션의 맥락 관리
- 에이전트 간 공유 데이터 저장
- 메시지 히스토리 추적

## 설치

### 1. 의존성 설치
```bash
pip install -r requirements.txt
```

### 2. 환경 변수 설정
`.env.example`을 `.env`로 복사하고 필요한 값을 설정하세요:

```bash
cp .env.example .env
```

`.env` 파일 설정:
```bash
# Claude API
ANTHROPIC_API_KEY=your_api_key_here

# Ollama (GCP)
OLLAMA_BASE_URL=http://your-gcp-instance:11434
OLLAMA_MODEL=llama2
```

## 사용 예제

### 기본 사용법

```python
import asyncio
from src.agents.orchestrator import OrchestratorAgent
from src.agents.llm_agent import ClaudeAgent
from src.agents.processor_agent import SummarizerAgent
from src.models.message import Message

async def main():
    # 1. Orchestrator 초기화
    orchestrator = OrchestratorAgent(name="MainOrchestrator")

    # 2. Agents 생성 및 등록
    claude = ClaudeAgent(name="Analyzer")
    summarizer = SummarizerAgent(name="Summarizer")

    orchestrator.register_agent(claude, "claude")
    orchestrator.register_agent(summarizer, "summarizer")

    # 3. 작업 실행
    task = Message(
        id="task-1",
        sender="user",
        receiver=orchestrator.agent_id,
        content={
            "workflow_type": "summarize_and_restructure",
            "llm_type": "claude",
            "prompt": "Analyze current AI trends",
            "summarize_instructions": "Create a concise summary"
        }
    )

    response = await orchestrator.handle_message(task)
    print(response.result)

asyncio.run(main())
```

### 예제 실행

```bash
# 기본 예제
python examples/basic_example.py

# 파이프라인 예제
python examples/pipeline_example.py

# 병렬 실행 예제
python examples/parallel_example.py
```

## 프로젝트 구조

```
Claude_Multi_aget/
├── src/
│   ├── agents/              # Agent 구현
│   │   ├── base_agent.py    # 기본 Agent 인터페이스
│   │   ├── llm_agent.py     # Claude/Ollama Agent
│   │   ├── processor_agent.py  # JSON 처리/요약 Agent
│   │   └── orchestrator.py  # 오케스트레이터
│   ├── models/              # 데이터 모델
│   │   ├── message.py       # 메시지 모델
│   │   └── agent_state.py   # Agent 상태 모델
│   ├── config/              # 설정
│   │   └── settings.py      # 환경 설정
│   └── utils/               # 유틸리티
├── examples/                # 사용 예제
├── tests/                   # 테스트
├── requirements.txt         # 의존성
└── README.md
```

## 아키텍처

### Agent 통신 흐름

```
User
  ↓
OrchestratorAgent (맥락 관리)
  ↓
  ├─→ ClaudeAgent/OllamaAgent → JSON 결과
  │                                ↓
  └─→ SummarizerAgent ────→ 요약/재구성된 결과
                                   ↓
                                 User
```

### 주요 컴포넌트

1. **BaseAgent**: 모든 에이전트의 기본 클래스
   - 상태 관리
   - 메시지 처리
   - 에러 핸들링

2. **OrchestratorAgent**: 전체 시스템 조율
   - 에이전트 등록 및 관리
   - 워크플로우 실행
   - 컨텍스트 관리

3. **LLM Agents**: AI 모델 연동
   - Claude API 통합
   - Ollama 통합
   - 대화 히스토리 관리

4. **Processor Agents**: 데이터 처리
   - JSON 변환/필터링
   - 데이터 요약
   - 결과 통합

## 확장 가능성

### 통신 방식 확장

현재는 직접 함수 호출로 구현되어 있지만, 다음과 같이 확장 가능합니다:

1. **Redis Pub/Sub**: 비동기 메시지 큐
2. **FastAPI**: REST API 엔드포인트
3. **RabbitMQ/Celery**: 엔터프라이즈급 메시지 큐

### 새로운 Agent 추가

```python
from src.agents.base_agent import BaseAgent

class CustomAgent(BaseAgent):
    async def process(self, message):
        # 커스텀 로직 구현
        pass

    async def _execute_task(self, task_data):
        # 작업 실행 로직
        pass
```

## 라이선스

MIT License

## 기여

이슈 및 PR은 언제든지 환영합니다!
