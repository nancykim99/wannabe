# Analysis Result JSON Guide

이 문서는 분석 상세 조회 API의 `resultJson` 구조와, 프론트에서 현재 어떤 변수로 받아서 쓰는지를 정리한 문서다.

## 1. 응답 구조

분석 상세 조회 응답의 핵심 데이터는 아래 구조를 가진다.

```json
{
  "video": {},
  "similarity": {},
  "timeline": {},
  "pose_2d": {},
  "meta": {}
}
```

각 블록의 의미는 다음과 같다.

- `video`
  - 분석 대상 영상 정보
- `similarity`
  - 분석 점수, worst phase, worst joint, 피드백
- `timeline`
  - 서브 분석 타임라인 정보
- `pose_2d`
  - 프레임별 2D pose landmark 정보
- `meta`
  - 스키마 버전, 생성 시각

## 2. 프론트 타입 매핑

현재 프론트 타입은 아래 파일에 정의되어 있다.

- [analysis.ts](c:/Users/SSAFY/Desktop/S14P21A405/FE/wannabe/src/types/analysis.ts)

주요 타입 매핑은 다음과 같다.

- `AnalysisResultJsonDto`
  - `resultJson` 전체 구조
- `AnalysisTimelineDto`
  - `resultJson.timeline`
- `AnalysisPhaseDto`
  - `resultJson.timeline.phases[]`
- `Pose2dDto`
  - `resultJson.pose_2d`
- `Pose2dFrameDto`
  - `resultJson.pose_2d.frames[]`
- `Pose2dLandmarkDto`
  - `resultJson.pose_2d.frames[].landmarks[]`
- `AnalysisSimilarityDto`
  - `resultJson.similarity`
- `AnalysisMetaDto`
  - `resultJson.meta`

## 3. 현재 프론트 변수 정리

현재 분석 상세 페이지에서 사용하는 주요 변수는 아래와 같다.

- `resultJson`
  - 분석 결과 전체 원본
  - API 레이어에서 그대로 보존하는 공용 데이터
- `timeline`
  - `resultJson.timeline`만 분리한 값
  - 타임라인 UI가 직접 사용할 수 있는 데이터
- `phases`
  - `timeline.phases`
  - 실제 타임라인 컴포넌트가 사용하는 배열
- `videoUrl`
  - 분석된 서브 영상 재생 URL

정리하면 관계는 아래와 같다.

```ts
resultJson
  -> timeline
    -> phases
```

## 4. 사용 책임 분리

권장 사용 방식은 다음과 같다.

- API 레이어
  - `resultJson` 전체를 반환한다.
  - 편의용으로 `timeline`, `phases` 같은 파생값을 같이 반환한다.
- 타임라인 담당 코드
  - `timeline` 또는 `resultJson.timeline`만 사용한다.
- three.js 담당 코드
  - `resultJson.pose_2d`만 사용한다.

즉, 공용 원본은 크게 받고, 각 기능이 필요한 조각만 꺼내 쓰는 구조다.

## 5. 타임라인에서 사용하는 필드

타임라인 기능에서 직접 필요한 필드는 아래다.

```ts
resultJson.timeline.phases;
```

phase 한 개의 구조는 다음과 같다.

```ts
{
  name: 'toss' | 'backswing' | 'finish',
  start_ms: number,
  end_ms: number,
  start_frame?: number,
  end_frame?: number
}
```

현재 프론트 타임라인 로직은 `name`, `start_ms`, `end_ms`를 사용한다.

## 6. three.js에서 사용할 필드

three.js 또는 avatar/pose 렌더링에서 필요한 필드는 아래다.

```ts
resultJson.pose_2d.frames;
```

frame 한 개의 구조는 다음과 같다.

```ts
{
  frame_index: number,
  time_sec: number,
  time_ms: number,
  phase?: string,
  landmarks: {
    x: number,
    y: number,
    z: number
  }[]
}
```

## 7. 권장 원칙

- `resultJson`은 API 레이어에서 잘라내지 않는다.
- 화면/기능 단에서 필요한 블록만 선택해서 사용한다.
- 타임라인은 `timeline.phases` 기준으로 구현한다.
- pose 렌더링은 `pose_2d.frames` 기준으로 구현한다.
