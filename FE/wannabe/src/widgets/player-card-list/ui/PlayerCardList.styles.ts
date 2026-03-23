import { Dimensions, StyleSheet } from 'react-native';

const { width: SCREEN_WIDTH } = Dimensions.get('window');

// 카드 크기 및 간격 상수 (snapToInterval 계산에도 사용)
export const CARD_WIDTH = SCREEN_WIDTH * 0.72;
export const CARD_HEIGHT = CARD_WIDTH * 1.45;
export const CARD_SPACING = 16;

export const styles = StyleSheet.create({
  list: {
    flexGrow: 0,
  },
  // 첫 번째 카드와 마지막 카드가 화면 중앙에 오도록 좌우 패딩 계산
  listContent: {
    paddingLeft: (SCREEN_WIDTH - CARD_WIDTH) / 2,
    paddingRight: (SCREEN_WIDTH - CARD_WIDTH) / 2 - CARD_SPACING,
  },
  cardMargin: {
    marginRight: CARD_SPACING,
  },
  cardImage: {
    width: '100%',
    height: '100%',
  },
  // 비선택 카드에 적용되는 반투명 어두운 오버레이
  cardDimOverlay: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(0, 0, 0, 0.2)',
  },
});
