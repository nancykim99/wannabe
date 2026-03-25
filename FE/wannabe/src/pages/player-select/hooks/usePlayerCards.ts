import { useState, useEffect } from 'react';

import { usePlayerDetector } from '@/features/create-analysis/hooks/usePlayerDetector';
import { useVideoFrameExtractor } from '@/features/create-analysis/hooks/useVideoFrameExtractor';
import { cropPersonImage } from '@/features/create-analysis/lib/yoloUtils';
import { PlayerItem } from '@/widgets/player-card-list/model/types';

export function usePlayerCards(videoUri: string | undefined) {
  const [playerItems, setPlayerItems] = useState<PlayerItem[]>([]);
  const [isCropping, setIsCropping] = useState(false);

  const { frames, isLoading: isExtractingFrames } = useVideoFrameExtractor(videoUri);
  const { frameScores, bestFrameTimeMs, isDetecting } = usePlayerDetector(frames);

  useEffect(() => {
    const bestFrame = frameScores.find((f) => f.isBest);
    if (!bestFrame || bestFrame.detections.length === 0) return;

    let cancelled = false;

    setIsCropping(true);
    const buildCards = async () => {
      try {
        // 면적 내림차순 정렬 후 상위 4개 (복식 기준)
        const topDets = [...bestFrame.detections]
          .sort((a, b) => (b.x2 - b.x1) * (b.y2 - b.y1) - (a.x2 - a.x1) * (a.y2 - a.y1))
          .slice(0, 4);

        const items: PlayerItem[] = await Promise.all(
          topDets.map(async (det, idx) => {
            const croppedUri = await cropPersonImage(
              bestFrame.uri,
              det,
              bestFrame.frameWidth,
              bestFrame.frameHeight,
            );
            return {
              id: String(idx + 1),
              label: `Player ${idx + 1}`,
              imageSource: { uri: croppedUri },
              bbox: {
                x: Math.round(det.x1 * bestFrame.frameWidth),
                y: Math.round(det.y1 * bestFrame.frameHeight),
                width: Math.round((det.x2 - det.x1) * bestFrame.frameWidth),
                height: Math.round((det.y2 - det.y1) * bestFrame.frameHeight),
              },
              frameTimeMs: bestFrame.timeMs,
            };
          }),
        );

        if (!cancelled) {
          setPlayerItems(items);
        }
      } finally {
        if (!cancelled) {
          setIsCropping(false);
        }
      }
    };

    buildCards();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [bestFrameTimeMs]);

  const isLoading = isExtractingFrames || isDetecting || isCropping || frameScores.length === 0;

  return { playerItems, isLoading };
}
