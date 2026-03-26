# Serve Sub-Extraction 2분대 최적화 + 진행률 로그

## 1) 배경/목표
- 대상: `detect_serve` 단계 (`router.py` / `total_service.py` / `detect_serve.py` 연계)
- 목표:
  - 20초 영상 기준 처리시간을 2분대(2:00~2:59)로 단축
  - 정확도 strict 동일 유지
  - FastAPI 실행 중 `Serve detection start` 이후 중간 진행 상태 가시화
- 제약:
  - CPU 경로 고정 (GPU/provider 변경 없음)
  - 모델/threshold/serve 판정 로직 의미 변경 금지

## 2) 병목 RCA 요약
- `pass1_collect`: seed 모드에서 전체 프레임 person 후보 탐색
- `pass2_process`: 프레임 단위 YOLO + MoveNet + RNN 업데이트 반복
- `clip_export`: 서브 클립별 프레임 seek/read/write 반복

## 3) 적용된 최적화 (정확도 영향 없음)
- 런타임 스레드 최적화:
  - YOLO ONNXRuntime `SessionOptions`에 CPU thread 설정 적용
  - MoveNet TFLite `Interpreter(num_threads=...)` 적용
  - 환경변수 `SERVE_POSE_CPU_THREADS`로 명시 가능 (미지정 시 자동)
- YOLO 경로 미세 최적화:
  - 후보 1개일 때 NMS 생략
  - full-frame 탐지 경로에서 불필요한 bbox 재매핑/객체 생성 우회
- pass2 루프 오버헤드 감소:
  - debug writer 비활성 시 debug frame 생성/그리기 함수 호출 완전 우회
- 메모리 정리:
  - seed 링크 완료 직후 `frame_candidates.clear()` 유지

## 4) 진행률 로그 규칙
- 로그 키 포맷(고정):
  - `stage`, `status`, `progress_pct`, `processed`, `total`, `elapsed_ms`
- detect_serve 단계:
  - `run_detection_e2e`
  - `pass1_collect` (seed 입력 시)
  - `seed_match_link` (seed 입력 시)
  - `pass2_process`
  - `clip_export`
  - `json_write`
- 진행률 출력:
  - 5% 경계 단위
  - 동일 stage에서 동일 경계는 1회만 출력

예시:
```text
serve-pose perf: cycle=detect_serve analysis_id=<uuid> stage=pass2_process status=progress
progress_pct=45 processed=270 total=600 elapsed_ms=41234.120 detail=-
```

## 5) 상관관계(correlation) 추적
- `total_service._build_detect_serve_args`에서 `analysis_id`를 detect 인자로 전달
- detect_serve 로그의 `analysis_id`와 total 로그의 `total_analysis_id`를 1:1 매칭 가능

## 6) 벤치마크 방법
- 샘플: `AI/temp_pdh/tennis-serve-extractor/reference_serve_twice.mp4`
- 측정 기준:
  - `stage=run_detection_e2e status=ok`의 `elapsed_ms`
  - `stage=pass2_process status=ok`의 `elapsed_ms`
- 반복 횟수: 변경 전 3회 / 변경 후 3회, 중앙값 비교

PowerShell 예시:
```powershell
$env:PYTHONPATH="AI/src"
python AI/temp_pdh/tennis-serve-extractor/detect_serve.py `
  --video AI/temp_pdh/tennis-serve-extractor/reference_serve_twice.mp4 `
  --json-out AI/temp_pdh/tennis-serve-extractor/serve_result_seed.json `
  --serve-clips-dir AI/temp_pdh/tennis-serve-extractor/clips `
  --analysis-id bench-reference
```

## 7) 결과 기록 템플릿
| Metric | Before (ms) | After (ms) | Delta |
|---|---:|---:|---:|
| run_detection_e2e (median) | TBD | TBD | TBD |
| pass1_collect (median) | TBD | TBD | TBD |
| pass2_process (median) | TBD | TBD | TBD |
| clip_export (median) | TBD | TBD | TBD |

## 8) 정확도 strict 체크리스트
- `serve_count` 동일
- `serve_events[].frame_id` 동일
- `serve_clips[].clip_start_frame`, `clip_end_frame` 동일
- `tracking_mode`, `tracking_seed.match_strategy` 동일
- `tracked_player_boxes` 프레임별 bbox/null 동일

## 9) 한계/다음 레버
- strict 동일 제약으로 큰 폭의 알고리즘 단순화는 제외됨
- 2분대 미달 시:
  - CPU 리소스 상향
  - I/O 병목(디스크/컨테이너 볼륨) 점검
  - 동일 strict 조건 내에서 배치 처리/멀티프로세스 레이어 분리 검토
