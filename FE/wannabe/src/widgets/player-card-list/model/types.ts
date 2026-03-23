import { ImageSourcePropType } from 'react-native';

// 플레이어 선택 카드 아이템 타입
// TODO: YOLO 연결 시 imageSource → croppedUri(string), bbox(BBox) 필드로 교체
export type PlayerItem = {
  id: string;
  label: string; // YOLO 감지 클래스 레이블 (예: 'person')
  imageSource: ImageSourcePropType; // 크롭된 객체 이미지
};
