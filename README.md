# 워너비 (Wannabe)

> 프로 선수와 비교 분석해 내 테니스 자세를 교정해주는 AI 코칭 앱

스마트폰 단일 카메라로 촬영한 서브 영상을 AI가 분석하여, 워너비 선수의 동작과 비교한 정량적 피드백을 제공합니다.

## 핵심 기능

- **서브 영상 자동 클립 생성** — 촬영 영상에서 서브 구간을 자동으로 감지·분할
- **자세 비교 분석** — 사용자의 관절 움직임을 추적하여 프로 선수 동작과의 차이를 정량적으로 분석
- **교정 피드백 제공** — 분석 결과를 기반으로 개선 방안 제안

## 아키텍처

```
┌──────────────┐     REST/JWT     ┌──────────────┐    HTTP/Callback    ┌──────────────┐
│   Frontend   │ ◄──────────────► │   Backend    │ ◄────────────────► │  AI Service  │
│ React Native │                  │ Spring Boot  │                    │   FastAPI    │
│   (Expo)     │                  │              │                    │              │
└──────┬───────┘                  └──────┬───────┘                    └──────┬───────┘
       │                                 │                                   │
       │          ┌──────────────────────┼───────────────────────────────────┘
       │          │                      │
       ▼          ▼                      ▼
  ┌─────────┐ ┌───────┐ ┌────────────┐ ┌───────────┐
  │  MinIO  │ │ Redis │ │ PostgreSQL │ │ RabbitMQ  │
  │(Storage)│ │(Cache)│ │    (DB)    │ │ (Queue)   │
  └─────────┘ └───────┘ └────────────┘ └───────────┘
```

### 데이터 흐름

1. 사용자가 서브 영상을 촬영·업로드 (FE → MinIO)
2. 분석 요청 전송 (FE → BE)
3. BE가 AI 서비스에 비동기 분석 요청 (HTTP, 202 Accepted)
4. AI가 관절 추적·포즈 분석 후 결과를 콜백 (AI → BE)
5. FE에서 분석 결과 및 프로 선수 비교 화면 표시

## 기술 스택

| 영역 | 기술 |
|------|------|
| **Frontend** | React Native 0.83 · Expo 55 · TypeScript · Zustand · Expo Router |
| **Backend** | Spring Boot 3.2.3 · Java 17 · JPA · Spring Security |
| **AI** | FastAPI · MediaPipe · OpenCV · TensorFlow · ONNX Runtime |
| **Database** | PostgreSQL 17 · Redis |
| **Infra** | Docker Compose · MinIO · RabbitMQ · GitLab CI/CD |
| **Auth** | Google OAuth 2.0 · JWT (Access 30min / Refresh 7day) |

## 프로젝트 구조

```
S14P21A405/
├── FE/wannabe/          # React Native (Expo) 앱
│   └── src/
│       ├── app/         # 파일 기반 라우팅 (Expo Router)
│       ├── features/    # 기능별 모듈 (분석, 로그인, 영상 등)
│       ├── widgets/     # 복합 UI 위젯
│       └── shared/      # 공통 유틸, 상태관리, UI 컴포넌트
│
├── BE/wannabe/          # Spring Boot API 서버
│   └── src/main/java/com/ssafy/wannabe/
│       ├── domain/      # 도메인별 비즈니스 로직
│       │   ├── analysis/    # 분석 관리
│       │   ├── auth/        # 인증 (Google OAuth + JWT)
│       │   ├── user/        # 사용자
│       │   ├── video/       # 영상 처리
│       │   └── wannabe/     # 워너비(프로 선수) 프로필
│       └── common/      # 공통 설정, 예외, JWT, S3 클라이언트
│
├── AI/                  # Python AI 서비스
│   └── src/ai/
│       ├── apps/
│       │   ├── serve_pose/       # 서브 포즈 추출 API (port 8001)
│       │   └── score_tracking/   # 스코어 트래킹 API (port 8002)
│       ├── core/        # 공통 설정, 콜백, 로깅
│       └── workers/     # 배치 처리 워커
│
└── INFRA/               # Docker Compose 및 배포 설정
    ├── docker-compose.infra.yml    # PostgreSQL, Redis, RabbitMQ, MinIO
    ├── docker-compose.backend.yml  # Spring Boot
    ├── docker-compose.ai.yml       # AI 서비스
    └── spring/Dockerfile           # BE 멀티스테이지 빌드
```

## 로컬 개발 환경 설정

### 사전 요구사항

- Java 17, Node.js 18+, Python 3.11+
- Docker & Docker Compose
- Android Studio (에뮬레이터용)

### 1. 인프라 서비스 실행

```bash
# 공유 네트워크 생성
docker network create cmn_network

# PostgreSQL, Redis, RabbitMQ, MinIO 실행
docker compose -f INFRA/docker-compose.infra.yml up -d
```

### 2. Backend 실행

```bash
cd BE/wannabe
# application-dev.yml 에 맞게 .env 또는 환경변수 설정
./gradlew bootRun --args='--spring.profiles.active=dev'
```

API 기본 경로: `http://localhost:8080/api/v1`

### 3. AI 서비스 실행

```bash
cd AI
pip install -r requirements-common.txt -r requirements-serve-pose.txt
PYTHONPATH=src uvicorn ai.apps.serve_pose.main:app --reload --port 8001
```

### 4. Frontend 실행

```bash
cd FE/wannabe
npm install
npx expo start
```

에뮬레이터에서 BE 접근: `EXPO_PUBLIC_API_BASE_URL=http://10.0.2.2:8080`

## 주요 포트

| 서비스 | 포트 |
|--------|------|
| Spring Boot API | 8080 |
| Serve Pose AI | 8001 |
| Score Tracking AI | 8002 |
| PostgreSQL | 5432 |
| Redis | 6379 |
| RabbitMQ (AMQP / UI) | 5672 / 15672 |
| MinIO (API / Console) | 9000 / 9001 |

## CI/CD

GitLab CI 파이프라인: **lint → test → build → deploy**

- `release/*` 브랜치에서 변경 시 자동 빌드·배포
- BE: Checkstyle → JUnit → Docker build
- AI: Ruff → pytest → Docker build
- FE: ESLint + Prettier (Husky pre-commit)

## 팀 구성

SSAFY 14기 자율 프로젝트 A405팀
