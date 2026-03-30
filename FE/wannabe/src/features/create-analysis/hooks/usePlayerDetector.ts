import { useState, useEffect, useRef } from 'react';
import { loadTensorflowModel } from 'react-native-fast-tflite';
import { Asset } from 'expo-asset';
import yoloV8Model from '../../../../assets/models/yolov8n.tflite/yolov8n_float32.tflite';

import { type ExtractedFrame } from './useVideoFrameExtractor';
import {
  imageToFloat32Tensor,
  parsePersonDetections,
  filterStaticDetections,
  scoreFrame,
  type RawDetection,
} from '../lib/yoloUtils';
import { type FrameScore, type PlayerDetectionState } from '../model/types';

type TfliteModel = Awaited<ReturnType<typeof loadTensorflowModel>>;

/**
 * 추출된 프레임 배열에서 YOLO로 선수를 감지한다.
 *
 * 흐름:
 *  1. 모든 프레임에 YOLOv8n 추론 → raw person 감지 결과 수집
 *  2. cross-frame IoU stability로 정적 객체(관중/심판) 제거
 *  3. 필터링된 감지 결과로 재스코어링 → 최고 프레임 선택
 */
export function usePlayerDetector(frames: ExtractedFrame[]): PlayerDetectionState {
  const [frameScores, setFrameScores] = useState<FrameScore[]>([]);
  const [bestFrameTimeMs, setBestFrameTimeMs] = useState<number | null>(null);
  const [isDetecting, setIsDetecting] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const modelRef = useRef<TfliteModel | null>(null);

  useEffect(() => {
    if (frames.length === 0) return;

    let cancelled = false;

    const detect = async () => {
      setIsDetecting(true);
      setError(null);

      try {
        // 모델 최초 1회 로드
        if (!modelRef.current) {
          const asset = Asset.fromModule(yoloV8Model);
          await asset.downloadAsync();
          modelRef.current = await loadTensorflowModel({ url: asset.localUri! });
        }
        const model = modelRef.current;

        // ── 1단계: 전체 프레임 추론 ──────────────────────────────────────────
        const rawResults: { frame: ExtractedFrame; detections: RawDetection[] }[] = [];

        for (const frame of frames) {
          if (cancelled) return;
          const tensor = await imageToFloat32Tensor(frame.uri);
          const [outputTensor] = await model.run([tensor]);
          const detections = parsePersonDetections(outputTensor as Float32Array, 0.25);
          console.log(
            `[YOLO] frame ${frame.timeMs}ms → ${detections.length}개 감지:`,
            detections.map((d) => ({
              conf: d.confidence.toFixed(3),
              x1: d.x1.toFixed(3),
              y1: d.y1.toFixed(3),
              x2: d.x2.toFixed(3),
              y2: d.y2.toFixed(3),
              wh_ratio: ((d.x2 - d.x1) / (d.y2 - d.y1)).toFixed(2),
            })),
          );
          rawResults.push({ frame, detections });
          // GC가 이전 프레임의 tensor/픽셀 버퍼를 해제할 수 있도록 이벤트 루프에 양보
          await new Promise<void>((resolve) => setTimeout(resolve, 50));
        }

        if (cancelled) return;

        // ── 2단계: 모션 기반 필터링 (정적 객체 제거) ─────────────────────────
        const allRawDetections = rawResults.map((r) => r.detections);
        const filteredResults = rawResults.map((r, i) => ({
          frame: r.frame,
          detections: filterStaticDetections(
            r.detections,
            allRawDetections.filter((_, idx) => idx !== i),
            0.8, // stabilityThreshold: 80%+ 프레임에서 같은 위치여야 정적 객체로 판단
            0.5, // iouThreshold: 50% 이상 겹쳐야 같은 위치로 인식
          ),
        }));

        console.log(
          '[YOLO] 필터링 후:',
          filteredResults.map((r, i) => ({
            frame: r.frame.timeMs,
            before: rawResults[i].detections.length,
            after: r.detections.length,
            removed: rawResults[i].detections.length - r.detections.length,
          })),
        );

        // ── 3단계: 재스코어링 ─────────────────────────────────────────────
        const scores: Omit<FrameScore, 'isBest'>[] = [];

        for (const { frame, detections } of filteredResults) {
          const score = scoreFrame(detections);
          console.log(
            `[YOLO] score frame ${frame.timeMs}ms → personCount=${detections.length}, score(area>=0.01)=${score}`,
            detections.map((d) => ({
              area: ((d.x2 - d.x1) * (d.y2 - d.y1)).toFixed(4),
              wh_ratio: ((d.x2 - d.x1) / (d.y2 - d.y1)).toFixed(2),
              conf: d.confidence.toFixed(3),
            })),
          );
          scores.push({
            uri: frame.uri,
            timeMs: frame.timeMs,
            frameWidth: frame.width,
            frameHeight: frame.height,
            personCount: detections.length,
            score,
            detections,
          });
        }

        if (cancelled) return;

        // ── 4단계: 복식(4명) / 단식(2명) 기준 최적 프레임 선택 ───────────────
        // personCount(raw 감지 수) 기준으로 복식/단식 판단 (score는 area 필터로 달라질 수 있음)
        const hasDoubles = scores.some((s) => s.personCount >= 4);
        const targetCount = hasDoubles ? 4 : 2;
        console.log(
          `[YOLO] hasDoubles=${hasDoubles}, targetCount=${targetCount}`,
          scores.map((s) => ({ t: s.timeMs, personCount: s.personCount, score: s.score })),
        );

        const bestScore = scores.reduce<Omit<FrameScore, 'isBest'> | null>((best, s) => {
          if (!best) return s;
          return Math.abs(s.score - targetCount) < Math.abs(best.score - targetCount) ? s : best;
        }, null);

        const bestFrame = bestScore
          ? (frames.find((f) => f.timeMs === bestScore.timeMs) ?? null)
          : null;

        if (cancelled || !bestFrame) return;

        setFrameScores(scores.map((s) => ({ ...s, isBest: s.timeMs === bestFrame!.timeMs })));
        setBestFrameTimeMs(bestFrame.timeMs);
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err : new Error('객체 인식에 실패했습니다.'));
        }
      } finally {
        if (!cancelled) setIsDetecting(false);
      }
    };

    detect();
    return () => {
      cancelled = true;
    };
  }, [frames]);

  return { frameScores, bestFrameTimeMs, isDetecting, error };
}
