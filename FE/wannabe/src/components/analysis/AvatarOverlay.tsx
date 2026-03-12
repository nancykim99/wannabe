import React, { useEffect, useState } from 'react';
import { View, LayoutChangeEvent } from 'react-native';
import { styles } from '@/components/analysis/AvatarOverlay.styles';
import NeonSkeletonSkia from '@/components/analysis/NeonSkeletonSkia';
import type { Landmark } from '@/components/analysis/NeonSkeletonSkia';

// 에셋에서 추출한 정적 JSON 모션 데이터 (경로는 프로젝트 트리에 맞게 확실히 지정하세요)
const MOTION_DATA = require('../../../assets/motion/02.json');

interface OverlayProps {
  isPlaying: boolean;
  currentTime?: number; // 비디오의 실제 재생시간 (부모로부터 주입받음)
}

export default function AvatarOverlay({ isPlaying, currentTime = 0 }: OverlayProps) {
  const [currentLandmarks, setCurrentLandmarks] = useState<Landmark[]>([]);

  // 캔버스 크기를 동적으로 받아 비율 찌그러짐 원천 차단
  const [containerSize, setContainerSize] = useState({ width: 0, height: 0 });

  useEffect(() => {
    // 백엔드 연동 이슈로 주석처리
    //if (!MOTION_DATA || MOTION_DATA.length === 0) return;

    // 0.변경할 코드 (에러 방어 로직 강화):
    // 1. 배열인지 명확히 확인
    // 2. 내부 구조가 { data: [...] } 처럼 감싸져있는 JSON일 경우를 대비해 실제 배열을 타겟팅
    const motionArray = Array.isArray(MOTION_DATA)
      ? MOTION_DATA
      : (MOTION_DATA?.pose_2d?.frames || MOTION_DATA?.data || MOTION_DATA?.default || []);
    if (!motionArray || motionArray.length === 0) {
      console.warn("AvatarOverlay: 모션 데이터가 없습니다. 렌더링을 대기합니다.");
      return;
    }
    //MotionData대신 motioArray 사용
    const totalTime = motionArray[motionArray.length - 1].time_sec;
    let elapsed = currentTime % totalTime; // 비디오가 루프할 때 시간도 리셋

    // 현재 비디오 시간에 가장 근접한 프레임(방향) 찾기
    let idx = 0;
    while (idx < motionArray.length - 1 && motionArray[idx + 1].time_sec <= elapsed) {
      idx++;
    }

    // 모바일 프레임 드랍 완화용 보간(Lerp) 로직
    if (idx < motionArray.length - 1) {
      const currentFrame = motionArray[idx];
      const nextFrame = motionArray[idx + 1];
      const timeDiff = nextFrame.time_sec - currentFrame.time_sec;
      const progress = timeDiff > 0 ? (elapsed - currentFrame.time_sec) / timeDiff : 0;

      const lerped = currentFrame.landmarks.map((lm: Landmark, i: number) => {
        const nextLm = nextFrame.landmarks[i];
        if (!nextLm) return lm;
        return {
          x: lm.x + (nextLm.x - lm.x) * progress,
          y: lm.y + (nextLm.y - lm.y) * progress,
          z: lm.z + (nextLm.z - lm.z) * progress,
        };
      });
      setCurrentLandmarks(lerped);
    } else {
      setCurrentLandmarks(motionArray[idx].landmarks);
    }
  }, [currentTime, isPlaying]);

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