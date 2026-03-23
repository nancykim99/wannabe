import { Dimensions, StyleSheet } from 'react-native';

const { width: SCREEN_WIDTH } = Dimensions.get('window');

export const CARD_WIDTH = SCREEN_WIDTH * 0.72;
export const CARD_HEIGHT = CARD_WIDTH * 1.45;
export const CARD_SPACING = 16;

export const styles = StyleSheet.create({
  list: {
    flexGrow: 0,
  },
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
  cardDimOverlay: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(0, 0, 0, 0.2)',
  },
});
