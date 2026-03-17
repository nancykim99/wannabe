import React, { useEffect, useState } from 'react';
import { View, LayoutChangeEvent } from 'react-native';
import { styles } from '@/components/analysis/AvatarOverlay.styles';
import NeonSkeletonSkia from '@/components/analysis/NeonSkeletonSkia';
import type { Landmark } from '@/components/analysis/NeonSkeletonSkia';
import MOTION_DATA from '../../../assets/motion/02.json';

// JSON 데이터 구조에 맞게 타입 정의
interface MotionFrame {
  time_sec: number;
  landmarks: Landmark[];
  [key: string]: unknown; // 기타 알 수 없는 속성 허용
}

interface MotionDataFormat {
  pose_2d?: { frames: MotionFrame[] };
  data?: MotionFrame[];
  default?: MotionFrame[];
}

// 가져온 JSON은 배열일 수도 있고, 위 객체 포맷일 수도 있음
type MotionImportType = MotionFrame[] | MotionDataFormat;

//모션 배열을 한 번만 파싱 (컴포넌트 외부에서 캐싱)
const rawMotionData = MOTION_DATA as unknown as MotionImportType;

const motionArray: MotionFrame[] = Array.isArray(rawMotionData)
  ? rawMotionData
  : (rawMotionData as MotionDataFormat)?.pose_2d?.frames ||
    (rawMotionData as MotionDataFormat)?.data ||
    (rawMotionData as MotionDataFormat)?.default ||
    [];
// 전체 재생 시간 (모션 데이터의 마지막 프레임 시간)
const totalTime = motionArray.length > 0 ? motionArray[motionArray.length - 1].time_sec : 1;

interface OverlayProps {
  isPlaying: boolean;
  currentTime?: number; // 비디오의 실제 재생시간 (부모로부터 주입받음)
}

export default function AvatarOverlay({ isPlaying, currentTime = 0 }: OverlayProps) {
  const [currentLandmarks, setCurrentLandmarks] = useState<Landmark[]>([]);

  // 캔버스 크기를 동적으로 받아 비율 찌그러짐 원천 차단
  const [containerSize, setContainerSize] = useState({ width: 0, height: 0 });

  // [2단계 적용 전의 로직]
  // requestAnimationFrame이 없으며 비디오 이벤트(100ms마다)가 발생하여
  // currentTime props가 바뀔 때만 LERP 계산 후 렌더링
  useEffect(() => {
    if (motionArray.length === 0) {
      console.warn('AvatarOverlay: 모션 데이터가 없습니다. 렌더링을 대기합니다.');
      return;
    }

    // 일시정지 상태면 계산을 건너뜀
    if (!isPlaying) return;

    const elapsed = currentTime % totalTime;

    // 현재 비디오 시간에 가장 근접한 키프레임 인덱스 탐색
    let idx = 0;
    while (idx < motionArray.length - 1 && motionArray[idx + 1].time_sec <= elapsed) {
      idx++;
    }

    // 키프레임 사이를 LERP(선형 보간)하여 부드러운 중간값 계산
    if (idx < motionArray.length - 1) {
      const curr = motionArray[idx];
      const next = motionArray[idx + 1];
      const timeDiff = next.time_sec - curr.time_sec;
      const t = timeDiff > 0 ? (elapsed - curr.time_sec) / timeDiff : 0;

      const lerped = curr.landmarks.map((lm: Landmark, i: number) => {
        const nl = next.landmarks[i];
        if (!nl) return lm;
        return {
          x: lm.x + (nl.x - lm.x) * t,
          y: lm.y + (nl.y - lm.y) * t,
          z: lm.z + (nl.z - lm.z) * t,
        };
      });
      setCurrentLandmarks(lerped);
    } else {
      setCurrentLandmarks(motionArray[idx].landmarks);
    }
  }, [currentTime, isPlaying]); // requestAnimationFrame 없이 currentTime 의존성만 존재함

  const onLayout = (e: LayoutChangeEvent) => {
    setContainerSize({
      width: e.nativeEvent.layout.width,
      height: e.nativeEvent.layout.height,
    });
  };

  return (
    <View pointerEvents="none" style={styles.container} onLayout={onLayout}>
      {currentLandmarks.length > 0 && containerSize.width > 0 ? (
        <NeonSkeletonSkia
          landmarks={currentLandmarks}
          width={containerSize.width}
          height={containerSize.height}
        />
      ) : null}
    </View>
  );
}
