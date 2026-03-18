# wannabe 프로젝트 폴더 구조 및 파일 역할 문서

**작성 날짜:** 2026년 3월 10일  
**수정 날짜:** 2026년 3월 10일

---

## 🚀 설치 및 실행 방법 (Getting Started)

프로젝트를 클론(Clone)하거나 처음 전달받은 경우 다음 순서로 설치 및 실행을 진행합니다.

1. **의존성 설치**
   터미널에서 프로젝트 루트 디렉토리(`wannabe` 폴더)로 이동한 후 아래 명령어를 입력합니다.

   ```bash
   npm install
   ```

2. **앱 실행**
   기본 Expo 개발 서버를 엽니다.
   ```bash
   npx expo start
   ```
   또는 `package.json` 스크립트를 이용해 실행할 수 있습니다.
   - `npm start` (기본 실행)
   - `npm run android` (안드로이드 환경에서 실행)
   - `npm run ios` (iOS 환경에서 실행)
   - `npm run web` (웹 환경에서 실행)

---

## 📁 폴더 구조 및 역할

프로젝트 코드는 주로 `src/` 디렉토리에 위치해 있으며, 기능별로 다음과 같이 분리되어 있습니다.

- **`src/app/`**
  - Expo Router를 이용한 **파일 기반 라우팅(File-based Routing)** 폴더입니다.
  - 앱의 화면(페이지) 및 레이아웃을 정의합니다.
- **`src/components/`**
  - 재사용 가능한 **React UI 컴포넌트**들이 모여있는 폴더입니다.
  - 도메인/기능별로 다시 하위 폴더(`analysis`, `ServePhaseTimeline`, `common` 등)로 분리되어 관리됩니다.
- **`src/constants/`**
  - 앱 전역에서 공통으로 사용되는 **상수 데이터** (컬러코드, 설정값, 문자열 등)를 저장하는 폴더입니다.
- **`src/hooks/`**
  - 컴포넌트 간에 비즈니스 로직이나 상태 관리 로직을 재사용하기 위한 **Custom React Hooks**를 모아두는 폴더입니다.
- **`src/services/`**
  - 외부 API 통신(예: Axios를 통한 서버 요청) 등 **네트워크 로직 및 서비스 레이어** 관련 코드가 위치하는 폴더입니다.
- **`src/store/`**
  - 전역 상태 관리를 위한 폴더입니다. `Zustand` 라이브러리를 사용해 전역 상태(Global State) 스토어를 정의합니다.
- **`src/three/`**
  - **Three.js** 및 **React Three Fiber(R3F)** 와 관련된 3D 렌더링, 3D 모델 및 아바타 관련 로직/컴포넌트가 위치하는 특수 폴더입니다.
- **`src/types/`**
  - TypeScript의 **타입(Type) 및 인터페이스(Interface)** 선언 파일들을 모아두는 폴더로, 타입 안정성을 보장합니다.
- **`src/utils/`**
  - 복잡한 계산이나 날짜 포맷팅 등 컴포넌트에 종속되지 않은 **순수 유틸리티 함수**들을 모아두는 폴더입니다.
- **`assets/`**
  - 이미지, 폰트, 아이콘 등 앱에서 사용되는 **정적 자원(Static Assets)** 을 보관합니다.
- **`scripts/`**
  - 프로젝트 설정 초기화 등 개발 환경에서 구동되는 **Node.js 유틸리티 스크립트**가 위치합니다. (예: `reset-project.js`)

---

## 📐 컨벤션 (Convention) 규칙

프로젝트는 코드 품질과 일관성을 유지하기 위해 **ESLint**, **Prettier**, **Husky**, **lint-staged**를 사용합니다,

1. **Prettier (포매팅 규칙)**
   - `semi: true`: 명령문 끝에 세미콜론(;) 사용
   - `singleQuote: true`: 문자열에 작은따옴표(') 사용
   - `tabWidth: 2`: 들여쓰기는 스페이스 2칸
   - `trailingComma: "all"`: 여러 줄일 경우 마지막 요소 끝에 콤마(,) 추가
   - `printWidth: 100`: 한 줄의 최대 길이는 100자 제한
   - `endOfLine: "auto"`: OS에 맞는 줄바꿈 문자 자동 적용

2. **ESLint (코드 퀄리티 규칙)**
   - TypeScript 규칙 (`@typescript-eslint`) 및 React 권장 규칙을 따릅니다.
   - React 17 이상 버전의 JSX 변환을 지원하므로 `import React` 구문은 강제하지 않습니다. (`react-in-jsx-scope: off`)
   - **React Hooks 규칙 준수 필수**: 조건문/반복문 내에서 Hook 호출시 Error (`rules-of-hooks: error`), 의존성 배열 누락 시 Warning (`exhaustive-deps: warn`).
   - Prettier 규칙을 어길 경우 ESLint 에러로 취급하여 포매팅과 린팅을 통합관리합니다.
3. **Commit Convention (Husky & lint-staged)**
   - 커밋하기 전(`pre-commit`) 자동으로 변경된 파일들에 대해 `eslint --fix`와 `prettier --write`를 수행하여, 규칙에 맞지 않는 코드가 저장소에 올라가는 것을 방지합니다.

---

## 📄 주요 파일 구조 및 역할

- **`src/app/_layout.tsx`**
  - Expo Router의 **최상위 레이아웃** 설정 파일입니다. Native Stack Navigator를 구성하며 현재 기본 헤더를 숨김 처리(`headerShown: false`) 하고 있습니다.
- **`src/app/index.tsx`**
  - 앱의 최초 진입점(Entry 화면)입니다. 진입 시 바로 `/analysis/1` 경로로 리다이렉트(Redirect) 해줍니다.
- **`src/app/analysis/[id].tsx`**
  - 동적 라우팅이 적용된 메인 분석 페이지 화면입니다. URL의 파라미터(id)를 받아들여 화면을 렌더링합니다.
- **`src/components/analysis/VideoAreaSection.tsx`** (외 분석 컴포넌트)
  - 분석 페이지에서 비디오를 띄워주고 컨트롤하는 UI 영역을 담당하는 컴포넌트입니다.
- **`src/components/ServePhaseTimeline/ServePhaseTimeline.tsx`**
  - 폼/모션 분석 과정 중 서브(Serve) 동작 등의 페이즈(Phase) 진행 상태를 타임라인 형태로 시각화하는 컴포넌트입니다.
- **`src/components/common/header/OverlayHeader.tsx`**
  - 화면 상단에 플로팅 형태로 떠있는 모양의 재사용 가능한 공통 헤더 컴포넌트입니다.

### 루트 디렉토리 설정 파일

- **`package.json`**: 프로젝트의 이름, 버전, 스크립트(실행/빌드 명령어), 그리고 설치된 패키지(Dependencies, DevDependencies) 목록을 명시합니다.
- **`app.json`**: Expo 프레임워크 전용 설정 파일입니다. 앱의 이름, 슬러그(Slug), 아이콘, 스플래시 스크린 등 메타 정보를 구성합니다.
- **`tsconfig.json`**: TypeScript 컴파일러 설정 파일로, React Native 환경에 맞는 엄격한(Strict) 타입 체크 규칙을 정의합니다.
- **`eslint.config.mjs` & `.prettierrc`**: 앞서 컨벤션 내용에서 언급된 Lint 및 코드 포매팅 규칙이 물리적으로 작성된 파일입니다.
- **`global.css`**: Tailwind를 사용하거나 애플리케이션 전반에 걸쳐 적용될 전역 스타일 규칙이 정의된 CSS 파일입니다.

---

## 💡 추가 사항 (Architectural Notes)

- **3D 및 그래픽 기술 스택**: 3D 아바타 및 그래픽 렌더링을 위해 `three` 및 `@react-three/fiber`, `expo-three` 패키지를 적극적으로 활용하는 구조입니다.
- **상태 관리**: 상태 관리를 가볍고 빠르게 처리하기 위해 `zustand`를 채택하였습니다. 차후 전역 상태 모델링 시 `src/store` 내부에 정의합니다.
- **애니메이션 및 제스처**: 부드러운 UI 애니메이션 구동을 위해 `react-native-reanimated`와 `react-native-gesture-handler`가 세팅되어 있습니다.
