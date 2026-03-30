import { useState, useEffect } from 'react';
import { Audio } from 'expo-av';
import * as VideoThumbnails from 'expo-video-thumbnails';

export type ExtractedFrame = {
  uri: string;
  timeMs: number;
  width: number;
  height: number;
};

type FrameExtractionState = {
  /** 균등 추출된 프레임 배열 (uri + 시간) */
  frames: ExtractedFrame[];
  isLoading: boolean;
  error: Error | null;
};

/**
 * expo-av Audio.Sound으로 영상 컨테이너의 duration을 읽어온다.
 * Video 컴포넌트 렌더링 없이 메타데이터만 조회할 수 있다.
 */
async function getVideoDurationMs(videoUri: string): Promise<number> {
  const { sound } = await Audio.Sound.createAsync({ uri: videoUri });
  try {
    const status = await sound.getStatusAsync();
    if (status.isLoaded && status.durationMillis != null && status.durationMillis > 0) {
      console.log('[Duration]', status.durationMillis, 'ms');
      return status.durationMillis;
    }
    throw new Error('영상 길이를 가져올 수 없습니다.');
  } finally {
    await sound.unloadAsync();
  }
}

/**
 * 비디오에서 균등 간격으로 frameCount개의 프레임을 추출한다.
 *
 * 타임스탬프 계산 방식 (구간 중점 방식):
 *   interval = duration / frameCount
 *   timestamps = [interval/2, interval*3/2, interval*5/2, ...]
 * → 영상 앞/뒤 끝단을 피하면서 전체 구간을 고르게 커버한다.
 *
 * @param videoUri   - 로컬 비디오 URI
 * @param frameCount - 추출할 프레임 수 (기본값 10 -> 시연할 영상에 최적화 예정)
 */
export function useVideoFrameExtractor(
  videoUri: string | null | undefined,
  // Todo: 시연할 영상에 최적화할 예정
  frameCount: number = 6,
): FrameExtractionState {
  const [frames, setFrames] = useState<ExtractedFrame[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    if (!videoUri) return;

    let cancelled = false;

    const extractFrames = async () => {
      setIsLoading(true);
      setError(null);
      setFrames([]);

      try {
        // 1. 영상 총 길이(ms) 조회
        const durationMs = await getVideoDurationMs(videoUri);

        // 2. 균등 타임스탬프 계산 (구간 중점)
        const interval = durationMs / frameCount;
        const timestamps = Array.from({ length: frameCount }, (_, i) =>
          Math.round(interval / 2 + i * interval),
        );

        // 3. 각 시점의 프레임을 순차 추출 (병렬 시 메모리 스파이크 방지)
        const extractedFrames: ExtractedFrame[] = [];
        for (let i = 0; i < timestamps.length; i++) {
          if (cancelled) return;
          const r = await VideoThumbnails.getThumbnailAsync(videoUri, {
            time: timestamps[i],
            quality: 0.8,
          });
          extractedFrames.push({
            uri: r.uri,
            timeMs: timestamps[i],
            width: r.width,
            height: r.height,
          });
        }

        if (!cancelled) {
          setFrames(extractedFrames);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err : new Error('프레임 추출에 실패했습니다.'));
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    };

    extractFrames();

    return () => {
      cancelled = true;
    };
  }, [videoUri, frameCount]);

  return { frames, isLoading, error };
}
