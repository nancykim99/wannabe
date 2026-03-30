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
  // 카드 목록과 subtitle을 화면 중앙에 배치
  content: {
    flex: 1,
    justifyContent: 'center',
  },
  subtitle: {
    fontSize: 16,
    fontFamily: 'Pretendard-Medium',
    color: '#FFFFFF',
    textAlign: 'center',
    marginBottom: 28,
  },
  footer: {
    paddingHorizontal: 20,
    paddingTop: 20,
  },
  nextButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'flex-end',
    gap: 8,
    paddingVertical: 18,
    paddingHorizontal: 4,
  },
  nextButtonText: {
    fontSize: 18,
    fontFamily: 'Pretendard-Bold',
    color: colors.accent,
  },
});
