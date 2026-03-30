import { type RawDetection } from '../lib/yoloUtils';

export type FrameScore = {
  uri: string;
  timeMs: number;
  frameWidth: number;
  frameHeight: number;
  /** NMS 이후 감지된 전체 person 수 */
  personCount: number;
  /** MIN_PERSON_AREA 필터 적용 후 유효 person 수 (최적 프레임 선택 기준) */
  score: number;
  isBest: boolean;
  detections: RawDetection[];
};

export type PlayerDetectionState = {
  frameScores: FrameScore[];
  /** YOLO 스코어링으로 선택된 프레임의 시간 (ms) */
  bestFrameTimeMs: number | null;
  isDetecting: boolean;
  error: Error | null;
};
