# 2단계 적용 이전 상태 복구 확인 및 코드

네, `animation_smoothing_execution_plan.md`에 명시된 **2단계: `requestAnimationFrame` 기반 독립 렌더 루프 도입** 적용 이전 상태로 안전하게 되돌릴 수 있습니다.

2단계가 적용되기 전의 마지막 상태는, 비디오 플레이어의 `timeUpdate` 이벤트(100ms 주기)가 발생할 때마다 전달되는 `currentTime` 값에 의존하여 React의 `useEffect([currentTime])` 훅이 동작하는 구조였습니다. 즉, 자체 애니메이션 루프 없이 부모로부터 받은 시간 값을 기반으로 한 번씩만 선형 보간(LERP)을 계산하고 멈추는 방식이었습니다.

아래는 실행 계획서의 2단계가 적용되기 전(마지막 상태)의 `AvatarOverlay.tsx` 전체 코드입니다. 이 코드로 덮어씌우면 완전히 이전 상태로 롤백할 수 있습니다.

## 복구된 `AvatarOverlay.tsx` 코드 (2단계 적용 전 마지막 상태)

```tsx
import React, { useEffect, useState } from 'react';
import { View, LayoutChangeEvent } from 'react-native';
import { styles } from '@/components/analysis/AvatarOverlay.styles';
import NeonSkeletonSkia from '@/components/analysis/NeonSkeletonSkia';
import type { Landmark } from '@/components/analysis/NeonSkeletonSkia';

// 에셋에서 추출한 정적 JSON 모션 데이터
const MOTION_DATA = require('../../../assets/motion/02.json');

// 모션 배열을 한 번만 파싱 (컴포넌트 외부에서 캐싱)
const motionArray = Array.isArray(MOTION_DATA)
  ? MOTION_DATA
  : MOTION_DATA?.pose_2d?.frames || MOTION_DATA?.data || MOTION_DATA?.default || [];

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
```

## 추가 참고사항: 상태 롤백 시나리오 팁

만약 코드를 실제로 위 상태로 돌리게 된다면 추가로 아래 사항을 확인하시면 됩니다:

1. **`VideoAreaSection.tsx`**:
   1단계(비디오 인터벌 33ms 축소)는 실행 계획서 상에서 **취소(역효과)**되어 2단계 진행 전에 이미 `100ms`로 롤백된 상태였습니다. 현재 작성된 코드도 `timeUpdateEventInterval = 0.1` (100ms)이므로 `VideoAreaSection.tsx`는 추가로 수정할 필요가 없습니다.
2. **`[id].tsx`**:
   2단계 진행 전 상태에 맞춰, `VideoAreaSection`에서 넘겨준 `timeUpdate` 이벤트에 따라 단순하게 `setCurrentTime`을 호출하는 상태(현재 코드와 같음)로 두시면 됩니다.
3. 이 코드 상태로 되돌아가게 되면 `requestAnimationFrame`가 사라지기 때문에, 다시 예전처럼 이벤트가 들어오는 주기(100ms) 사이사이에 화면 보간 렌더링이 멈춰서 간헐적으로 아바타가 끊기게 됩니다.
