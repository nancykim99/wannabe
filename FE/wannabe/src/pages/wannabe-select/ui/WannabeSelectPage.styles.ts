import { StyleSheet } from 'react-native';
import { colors } from '@/shared/constants/colors';

export const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.background,
  },
  backgroundImage: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
  },
  backgroundOverlay: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    height: '50%',
    zIndex: 0,
  },
  content: {
    flex: 1,
    justifyContent: 'center',
  },
  subtitle: {
    fontSize: 16,
    fontFamily: 'Pretendard-Medium',
    color: colors.white,
    textAlign: 'center',
    marginBottom: 28,
  },
  footer: {
    paddingHorizontal: 20,
    paddingTop: 20,
  },
  analyzeButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'flex-end',
    gap: 8,
    paddingVertical: 18,
    paddingHorizontal: 4,
  },
  analyzeButtonText: {
    fontSize: 18,
    fontFamily: 'Pretendard-Bold',
    color: colors.accent,
  },
  loader: {
    flex: 1,
  },
});
