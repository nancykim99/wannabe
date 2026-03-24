# Analysis JSON Structure to Markdown Mapping

이 문서는 사용자의 동작을 분석한 최신 데이터 포맷인 `analysis.json`의 구조를 살펴보고, 해당 데이터가 향후 UI 컴포넌트나 분석 리포트(Markdown 포맷 혹은 웹 View)로 어떻게 변환되어 활용될 수 있는지 매핑한 문서입니다.

## 1. 개요 (Overview)

- **데이터 소스**: AI 모션 분석 모델 출력 결과 (`analysis.json`)
- **주요 내용**: 사용자의 서브(Serve) 동작을 비디오로 분석하여 도출한 전체 유사도, 구간별 관절 오차, 프레임 타임라인, Frame-by-Frame 스켈레톤 랜드마크 정보.
- **포맷 활용**: 피드백 마크다운 자동 생성, 3D/2D 애니메이션 시각화, 상세 분석 결과 Dashboard 생성에 기준으로 활용됩니다.

---

## 2. 데이터 구조 분해 및 변환 매핑 전략

### 2.1. Video (비디오 경로 정보)

```json
"video": {
  "user_serve_video_s3_uri": "file:///C:/.../input.mp4"
}
```

- **마크다운 변환**: 비디오를 직접 삽입하거나 첨부파일 다운로드 링크 표기.
- **UI 활용**: 사용자의 원본 플레이 비디오 뷰어 컴포넌트의 `src` 데이터로 바인딩.

### 2.2. Similarity (유사도 및 피드백 분석 결과)

```json
"similarity": {
  "total_score": 40.87,
  "worst_phase": "toss",
  "worst_joint": "RightShoulder",
  "feedback_message": "Overall similarity 40.9% - biggest issue in toss / RightShoulder",
  "joint_errors_by_phase": { ... }
}
```

- **마크다운/뷰 변환**: 종합 결과 요약 섹션으로 렌더링.
  - **종합 점수 표출**: `total_score`를 기반으로 한 진행도(Progress bar)나 퍼센트를 크고 강조되게 보여줌.
  - **피드백 텍스트 추출**: `feedback_message`를 Alert 박스나 강조된 텍스트 블록으로 최상단 노출.
  - **세부 문제점 테이블/차트화**:
    - 가장 문제가 되는 구간(`worst_phase`)과 관절(`worst_joint`)을 강조.
    - `joint_errors_by_phase` 정보를 기반으로, 각 Phase(toss, backswing, finish) 내 랜드마크별 에러치를 막대그래프나 표 형태로 나열. 점수가 높은 부위일수록 오답(붉은색)으로 표시 처리.

### 2.3. Timeline (시간축 분석 및 구간 나눔 단계)

```json
"timeline": {
  "fps": 30.0,
  "start_frame": 0,
  "end_frame": 48,
  "phases": [
    {
      "name": "toss",
      "start_ms": 0.0,
      "end_ms": 666.6
    }, ...
  ],
  "frame_times_ms": [0.0, 33.3, 66.6, ...]
}
```

- **마크다운/뷰 변환**:
  - 서브의 주요 단계(Phase)들의 소요 시간과 단계 테이블 정보 생성.
- **UI 활용**:
  - 비디오 타임라인 프로그레스 바(Progress Bar)의 하단 인디케이터로 사용.
  - "Toss (0.0s ~ 0.6s)", "Backswing (0.6s ~ 1.2s)" 등 각 라벨을 클릭하면, 재생 위치가 해당 구간 시작(`start_ms`)으로 이동하도록 Action 이벤트 분기.

### 2.4. 2D Pose 스켈레톤 좌표 (`pose_2d_reference` & `pose_2d_user`)

```json
"pose_2d_reference": { ... }, // 프로/전문가(비교 대상) 기준 포즈
"pose_2d_user": {             // 사용자 본인 포즈
  "type": "mediapipe_pose_landmarks",
  "landmark_count": 33,
  "frames": [
    {
      "frame_index": 0,
      "time_ms": 0.0,
      "phase": "toss",
      "landmarks": [ { "x": 0.43, "y": 0.55, "z": -0.08 }, ... ]
    }
  ]
}
```

- **데이터 성격**:
  - `pose_2d_reference`: 교보재(정답)가 되는 프로 선수나 지정된 타겟의 스켈레톤 데이터.
  - `pose_2d_user`: 분석을 의뢰한 사용자 본인의 스켈레톤 데이터.
  - 각 프레임마다 동일하게 33개의 MediaPipe 좌표(x, y, z 정규화 값)를 가집니다.
- **마크다운/뷰 변환 (렌더링 매핑)**:
  - 텍스트 렌더링보다는 Expo Skia, Three.js 등을 이용한 **듀얼 스켈레톤/아바타(Dual Avatar) 오버레이 렌더링**의 원천 데이터로 사용.
  - 프레임 애니메이션 루프 내에서, 비디오의 경과시간(`time_ms`)과 대응되는 `frames[i]`를 찾아 캐릭터 뼈대(Bone)를 업데이트.
  - 레퍼런스 모델(가령 반투명 혹은 파란색)과 사용자 모델(기본 색상)을 동일 씬에 겹쳐서 재생.
  - **시급한 문제 시각화**: `similarity.joint_errors_by_phase` 정보에 기반해, 사용자 스켈레톤(`pose_2d_user`) 중 에러가 큰 랜드마크 포인트(예: RightShoulder)나 그 주변 뼈대를 붉은색(Red) 등으로 강조하여 시각적인 피드백을 제공하는 로직에 응용합니다.
