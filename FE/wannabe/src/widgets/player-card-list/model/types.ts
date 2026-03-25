import { ImageSourcePropType } from 'react-native';

// 플레이어 선택 카드 아이템 타입
export type PlayerItem = {
  id: string;
  label: string;
  imageSource: ImageSourcePropType;
  /** 원본 프레임 기준 픽셀 좌표 */
  bbox: {
    x: number;
    y: number;
    width: number;
    height: number;
  };
  /** bbox가 속한 프레임의 타임스탬프 (ms) */
  frameTimeMs: number;
};
