import { StyleSheet, Dimensions } from 'react-native';
import { colors } from '@/shared/constants/colors';

const { height: SCREEN_HEIGHT } = Dimensions.get('window');

export const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.background,
  },
  gradient: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    height: SCREEN_HEIGHT * 0.65,
  },
  logoArea: {
    position: 'absolute',
    top: SCREEN_HEIGHT * 0.2,
    left: 0,
    right: 0,
    alignItems: 'center',
    gap: 12,
  },
  caption: {
    fontSize: 21,
    fontFamily: 'Pretendard-Black',
    color: '#000000',
  },
  logo: {
    width: 341,
    height: 65,
  },
  scrollContent: {
    flexGrow: 1,
  },
  spacer: {
    height: SCREEN_HEIGHT,
    justifyContent: 'flex-end',
    alignItems: 'center',
    paddingBottom: 48,
    backgroundColor: 'transparent',
  },
  dotWrapper: {
    width: 40,
    height: 40,
    alignItems: 'center',
    justifyContent: 'center',
  },
  dotOuter: {
    position: 'absolute',
    width: 28,
    height: 28,
    borderRadius: 14,
    backgroundColor: '#DFFF00',
  },
  dotInner: {
    width: 12,
    height: 12,
    borderRadius: 6,
    backgroundColor: '#DFFF00',
  },
  stepsOverlay: {
    height: SCREEN_HEIGHT,
    justifyContent: 'flex-end',
  },
  stepsBottom: {
    paddingHorizontal: 35,
    gap: 24,
  },
  stepRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 16,
  },
  stepBadge: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: '#DFFF00',
    alignItems: 'center',
    justifyContent: 'center',
  },
  stepBadgeText: {
    fontSize: 16,
    fontFamily: 'Pretendard-Black',
    color: '#000000',
  },
  stepText: {
    flex: 1,
    fontSize: 16,
    fontFamily: 'Pretendard-Bold',
    color: '#ffffff',
  },
  navPulseContainer: {
    position: 'absolute',
    left: 0,
    right: 0,
    alignItems: 'center',
  },
  navPulseWrapper: {
    width: 56,
    height: 20,
    alignItems: 'center',
    justifyContent: 'center',
  },
  navPulseLine: {
    width: 40,
    height: 3,
    borderRadius: 2,
    backgroundColor: '#DFFF00',
  },
});
