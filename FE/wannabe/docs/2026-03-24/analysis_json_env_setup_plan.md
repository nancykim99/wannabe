# Analysis JSON 수신 및 처리 환경 구축 계획

`analysis.json` 파일을 프론트엔드에서 안정적으로 수신하고 뷰단( UI/3D )에 연동하기 위한 아키텍처 및 환경 설정 계획입니다. `analysis_json_mapping.md`에 명시된 요구사항(비디오, 유사도, 타임라인, 스켈레톤 2D 포즈)을 바탕으로 작성되었습니다.

---

## 1. 통신 및 데이터 Fetching 전략

`analysis.json`에는 각 프레임별 33개의 랜드마크 좌표가 전부 들어있기 때문에 파일 사이즈가 비교적 클 수 있습니다. 따라서 백엔드 서버를 거치기보단 효율적인 다운로드 경로가 필요합니다.

- **S3 Pre-signed URL 매커니즘**:
  - 백엔드(Spring/AI서버)에서 분석 결과 JSON을 AWS S3 등에 적재하고, 프론트엔드는 다운로드용 Pre-signed URL만 API로 받아옵니다.
  - 프론트엔드에서 해당 URL로 `fetch`를 날려 JSON을 직접 로드합니다.
- **React Query (TanStack Query) 적용**:
  - `useQuery`를 도입하여 JSON 다운로드 진행 상태(로딩, 성공, 실패)를 쉽게 캐치합니다.
  - 한 번 다운로드한 분석 데이터는 캐싱 처리하여, 화면 전환 시마다 JSON을 재요청하지 않게 방지합니다.

## 2. 상태 관리 (State Management)

두 가지 성격의 상태를 나누어서 관리하는 환경을 추천합니다.

- **서버 상태 (JSON 원본)**: 위에서 셋팅한 `React Query`가 담당하여 원본 JSON 모델을 캐싱.
- **클라이언트 상태 (UI 조작/동기화)**: `Zustand`를 활용하여 비디오 플레이어의 `currentTime`, 배속(`playbackRate`), 선택된 탭 정보 등을 전역 상태 혹은 Provider 레벨에서 관리합니다.
  - 비디오 시간과 3D 아바타 프레임이 0.1초 단위로 맞물려 렌더링되도록 돕습니다.

## 3. TypeScript 타입(Type) 시스템 완비

가장 먼저 선행해야 할 "환경 세팅"의 코어는 JSON 구조를 그대로 본뜬 TypeScript Interface 작성입니다.

- **디렉토리 배치**: `src/entities/analysis/types/`
- **필수 생성 타입**:
  - `AnalysisSimilarityDto`: total_score, worst_phase, joint_errors_by_phase 등을 포함
  - `AnalysisTimelineDto`: fps, phases, frame_times_ms 배열 등을 포함
  - `AnalysisPoseFrameDto`: `time_ms`, `phase`, `landmarks(x,y,z)` 정보 포함
  - `AnalysisDataResponse`: 최상위 진입점 (video, similarity, timeline, pose_2d_reference, pose_2d_user 묶음)

## 4. 데이터 파싱 및 성능 최적화 (Performance Tuning)

모바일 기기에서 수막 개의 JSON Element를 한 번에 파싱하면 Main Thread 멈춤 현상(Jank)이 발생할 수 있습니다.

- **애니메이션 이후 파싱**: 화면 진입 애니메이션이 끝난 직후(`InteractionManager.runAfterInteractions`)에 JSON Fetch 로직을 수행하도록 배치합니다.
- **고속 검색용 인덱싱**: JSON 구조의 `pose_2d_user.frames` 배열을 비디오 경과 시간(`time_ms`) 기준으로 빠르게 찾기 위해, 데이터를 받아온 직후 `Map` 자료구조나 해시 매핑 형태로 한 번 변환(Pre-processing) 해두는 가공 레이어(Selector 로직)를 작성합니다.

## 5. 구현 우선순위 (Action Items)

1. **1단계**: `AnalysisDataResponse`를 비롯한 정확한 TypeScript 인터페이스 모듈 파일 신규 생성.
2. **2단계**: `useAnalysisJsonFetcher` 라는 Custom Hook을 구현하여 URL에서 JSON을 받아오는 React Query 세팅.
3. **3단계**: Zustand 스토어를 이용해 "현재 재생 중인 비디오 시간"을 구독(Subscribe)하고 있는 가상의 아바타 뷰어 컴포넌트 뼈대 생성.
4. **4단계**: Mock `analysis.json`을 연결하여 메모리 터짐(OOM)이나 렌더링 프레임 드랍이 없는지 테스트 완료 후 백엔드 연동.
