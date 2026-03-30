import { StyleSheet } from 'react-native';
import { colors } from '@/shared/constants/colors';

export const ACCENT = '#E6FF3F';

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

  /* 스크롤 없이 flex로 공간 분배 */
  content: {
    flex: 1,
    paddingHorizontal: 20,
    paddingTop: 40,
    justifyContent: 'flex-start',
  },

  /* 헤더 */
  header: {
    marginBottom: 14,
  },
  title: {
    fontSize: 22,
    fontFamily: 'Pretendard-Bold',
    color: '#FFFFFF',
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 13,
    color: '#8A9DC0',
  },

  /* 팁 카드 (글래스 효과) */
  tipsCard: {
    padding: 14,
    borderRadius: 14,
    overflow: 'hidden',
    marginBottom: 32,
    backgroundColor: 'rgba(255, 255, 255, 0.04)',
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.25)',
    shadowColor: 'rgba(255, 255, 255, 0.1)',
    shadowOffset: { width: 0, height: 8 },
    shadowOpacity: 1,
    shadowRadius: 16,
    elevation: 8,
  },
  tipsGradient: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
  },
  cardTitle: {
    fontSize: 15,
    fontFamily: 'Pretendard-SemiBold',
    color: '#FFFFFF',
    marginBottom: 10,
    zIndex: 1,
  },
  tipRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    marginBottom: 7,
    gap: 8,
    zIndex: 1,
  },
  tipIconWrapper: {
    width: 18,
    height: 18,
    borderRadius: 9,
    backgroundColor: 'transparent',
    alignItems: 'center',
    justifyContent: 'center',
    flexShrink: 0,
  },
  tipText: {
    flex: 1,
    fontSize: 14,
    color: '#B0C4DE',
    lineHeight: 20,
  },

  /* 구도 가이드 이미지 — 남은 공간의 75% */
  guideImage: {
    flex: 0.9,
    width: '100%',
    borderRadius: 12,
    alignSelf: 'center',
    marginBottom: -10,
  },

  guideLabel: {
    fontSize: 16,
    fontFamily: 'Pretendard-SemiBold',
    color: 'rgba(255, 255, 255, 0.5)',
    textAlign: 'center',
    marginTop: 0,
  },

  /* 하단 버튼 */
  footer: {
    paddingHorizontal: 20,
    paddingVertical: 14,
  },
  uploadButton: {
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    paddingVertical: 18,
    paddingHorizontal: 4,
  },
  uploadButtonText: {
    fontSize: 18,
    fontFamily: 'Pretendard-Bold',
    color: colors.accent,
  },
});
