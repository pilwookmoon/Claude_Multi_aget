# 시스템 아키텍처

## 개요

이 시스템은 Python 기반의 다중 에이전트 협업 프레임워크입니다. 각 에이전트는 독립적으로 작동하면서도 Orchestrator를 통해 조율되어 복잡한 작업을 처리합니다.

## 핵심 설계 원칙

### 1. 모듈성 (Modularity)
- 각 Agent는 독립적인 모듈로 설계
- 새로운 Agent 타입을 쉽게 추가 가능
- 느슨한 결합(Loose Coupling)을 통한 확장성

### 2. 메시지 기반 통신
- 모든 Agent 간 통신은 표준화된 Message 모델 사용
- 비동기(async/await) 처리로 효율적인 리소스 활용
- 타입 안전성을 위한 Pydantic 모델 사용

### 3. 맥락 관리 (Context Management)
- Orchestrator가 전역 컨텍스트 유지
- 에이전트 간 데이터 공유
- 메시지 히스토리 추적

## 컴포넌트 상세

### 1. BaseAgent (기본 에이전트)

```
BaseAgent (Abstract)
├── 상태 관리
│   ├── agent_id: 고유 식별자
│   ├── name: 에이전트 이름
│   └── state: AgentState (IDLE, BUSY, ERROR, OFFLINE)
├── 메시지 처리
│   ├── handle_message(): 메시지 수신 및 에러 처리
│   ├── process(): 구체적인 처리 로직 (추상 메서드)
│   └── _execute_task(): 작업 실행 (추상 메서드)
└── 로깅
    └── logger: 에이전트별 로거
```

**책임**:
- 에이전트 생명주기 관리
- 에러 핸들링
- 상태 추적

### 2. LLM Agents (언어 모델 에이전트)

#### ClaudeAgent
```
ClaudeAgent extends BaseAgent
├── Claude API 통합
│   ├── Anthropic SDK 사용
│   ├── 대화 히스토리 관리
│   └── JSON 응답 파싱
├── 설정
│   ├── model: 사용할 Claude 모델
│   ├── system_prompt: 시스템 프롬프트
│   └── max_tokens: 최대 토큰 수
└── 메서드
    ├── process(): 메시지 처리
    ├── _execute_task(): Claude API 호출
    └── clear_history(): 대화 히스토리 초기화
```

#### OllamaAgent
```
OllamaAgent extends BaseAgent
├── Ollama API 통합
│   ├── HTTP 기반 통신
│   ├── GCP 환경 지원
│   └── JSON 응답 파싱
├── 설정
│   ├── model: Ollama 모델 (llama2 등)
│   ├── base_url: Ollama 서버 URL
│   └── system_prompt: 시스템 프롬프트
└── 메서드
    ├── process(): 메시지 처리
    └── _execute_task(): Ollama API 호출
```

### 3. Processor Agents (데이터 처리 에이전트)

#### JsonProcessorAgent
```
JsonProcessorAgent extends BaseAgent
├── JSON 데이터 변환
│   ├── extract: 필드 추출
│   ├── transform: 데이터 변환
│   ├── merge: 객체 병합
│   └── filter: 조건부 필터링
└── 용도
    └── LLM 출력 전처리/후처리
```

#### SummarizerAgent
```
SummarizerAgent extends BaseAgent
├── LLM 기반 요약
│   ├── 내부적으로 ClaudeAgent 사용
│   └── 커스텀 요약 지침 지원
└── 용도
    └── JSON 데이터 요약 및 재구성
```

### 4. OrchestratorAgent (오케스트레이터)

```
OrchestratorAgent extends BaseAgent
├── 에이전트 관리
│   ├── register_agent(): 에이전트 등록
│   ├── get_agent(): 에이전트 조회
│   └── registered_agents: Dict[type, Agent]
├── 컨텍스트 관리
│   ├── context: ContextState
│   ├── update_context(): 컨텍스트 업데이트
│   └── get_context(): 컨텍스트 조회
├── 워크플로우 실행
│   ├── _simple_workflow(): 단일 에이전트
│   ├── _pipeline_workflow(): 순차 실행
│   ├── _parallel_workflow(): 병렬 실행
│   └── _summarize_and_restructure_workflow(): 요약 워크플로우
└── 히스토리
    └── task_history: 작업 히스토리
```

## 워크플로우 패턴

### 1. Simple Workflow
```
User → Orchestrator → Agent → Orchestrator → User
```
- 단일 에이전트 실행
- 가장 기본적인 패턴
- 빠른 응답 시간

### 2. Pipeline Workflow
```
User → Orchestrator → Agent1 → Agent2 → Agent3 → Orchestrator → User
```
- 순차적 데이터 변환
- 각 단계의 출력이 다음 단계의 입력
- ETL 패턴과 유사

예시:
```
Generate Data (LLM)
  → Extract Fields (Processor)
    → Summarize (Summarizer)
```

### 3. Parallel Workflow
```
User → Orchestrator → ┬→ Agent1 ┐
                       ├→ Agent2 ├→ Aggregator → User
                       └→ Agent3 ┘
```
- 동시 실행으로 성능 향상
- 독립적인 작업에 적합
- asyncio.gather() 사용

### 4. Summarize & Restructure Workflow
```
User → Orchestrator → LLM Agent → JSON Result
                         ↓
                    Summarizer Agent → Final Result → User
```
- 특화된 워크플로우
- LLM 출력 자동 요약
- 컨텍스트에 중간 결과 저장

## 데이터 모델

### Message Models

```python
Message
├── id: str
├── type: MessageType (TASK, RESPONSE, ERROR, STATUS)
├── sender: str
├── receiver: str
├── content: Dict[str, Any]
├── timestamp: datetime
└── context: Optional[Dict]

TaskMessage extends Message
├── task_id: str
└── priority: int

ResponseMessage extends Message
├── task_id: str
├── result: Dict[str, Any]
└── success: bool

ErrorMessage extends Message
├── error_code: str
├── error_message: str
└── traceback: Optional[str]
```

### State Models

```python
AgentState
├── agent_id: str
├── status: AgentStatus (IDLE, BUSY, ERROR, OFFLINE)
├── current_task: Optional[str]
├── last_updated: datetime
└── metadata: Dict[str, Any]

ContextState
├── session_id: str
├── messages: List[Dict]
├── shared_data: Dict[str, Any]
├── created_at: datetime
└── updated_at: datetime
```

## 통신 플로우

### 전형적인 요청-응답 플로우

1. **사용자 요청**
   ```python
   task = Message(
       id="task-1",
       sender="user",
       content={"workflow_type": "simple", ...}
   )
   ```

2. **Orchestrator 수신**
   - 메시지 검증
   - 워크플로우 타입 결정
   - 적절한 에이전트 선택

3. **Agent 실행**
   - 상태를 BUSY로 변경
   - 작업 실행
   - 상태를 IDLE로 복원

4. **응답 생성**
   ```python
   response = ResponseMessage(
       id="resp-1",
       task_id="task-1",
       result={...},
       success=True
   )
   ```

5. **컨텍스트 업데이트**
   - 메시지 히스토리에 추가
   - 공유 데이터 업데이트

## 확장 포인트

### 1. 새로운 Agent 추가

```python
from src.agents.base_agent import BaseAgent

class CustomAgent(BaseAgent):
    async def process(self, message: Message):
        result = await self._execute_task(message.content)
        return ResponseMessage(...)

    async def _execute_task(self, task_data: Dict):
        # Custom logic here
        return {"custom": "result"}
```

### 2. 새로운 Workflow 추가

```python
# orchestrator.py에 추가
async def _custom_workflow(self, task_data: Dict) -> Dict:
    # Custom workflow logic
    pass
```

### 3. 통신 계층 교체

현재: 직접 함수 호출
```python
response = await agent.handle_message(message)
```

Redis Pub/Sub로 변경:
```python
# Publisher
redis.publish(agent_channel, message.json())

# Subscriber
async def message_handler(channel, message):
    response = await agent.handle_message(Message.parse_raw(message))
    redis.publish(response_channel, response.json())
```

## 보안 고려사항

1. **API 키 관리**
   - 환경 변수 사용 (.env)
   - 절대 코드에 하드코딩하지 않음

2. **입력 검증**
   - Pydantic 모델을 통한 타입 체크
   - 악의적인 입력 필터링

3. **에러 처리**
   - 민감한 정보 노출 방지
   - 적절한 로깅

## 성능 최적화

1. **비동기 처리**
   - async/await 패턴 사용
   - 병렬 실행 지원

2. **연결 재사용**
   - HTTP 연결 풀링
   - API 클라이언트 재사용

3. **캐싱 전략**
   - Redis 통합 준비
   - 결과 캐싱 가능

## 모니터링 및 디버깅

1. **로깅**
   - 각 Agent별 전용 로거
   - 구조화된 로그 형식

2. **상태 추적**
   - AgentState를 통한 실시간 상태 확인
   - 작업 히스토리 유지

3. **컨텍스트 검사**
   - 전역 컨텍스트 조회 가능
   - 메시지 히스토리 추적

## 다음 단계

1. **고급 기능**
   - 에이전트 간 직접 통신
   - 동적 에이전트 생성
   - 장애 복구 메커니즘

2. **확장성**
   - 분산 시스템 지원
   - 로드 밸런싱
   - 수평적 확장

3. **UI/UX**
   - 웹 대시보드
   - 실시간 모니터링
   - 시각화 도구
