import { StyleSheet } from 'react-native';
import { colors } from '@/shared/constants/colors';

export const ACCENT = '#E6FF3F';

export const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.background,
  },

  /* 스크롤 없이 flex로 공간 분배 */
  content: {
    flex: 1,
    paddingHorizontal: 20,
    justifyContent: 'flex-start',
  },

  /* 헤더 */
  header: {
    marginBottom: 14,
  },
  title: {
    fontSize: 22,
    fontWeight: '700',
    color: '#FFFFFF',
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 13,
    color: '#8A9DC0',
  },

  /* 팁 카드 */
  tipsCard: {
    backgroundColor: '#0D1626',
    borderRadius: 14,
    padding: 14,
    borderWidth: 1,
    borderColor: '#1A2A4A',
    marginBottom: 20,
  },
  cardTitle: {
    fontSize: 15,
    fontWeight: '600',
    color: '#FFFFFF',
    marginBottom: 10,
  },
  tipRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    marginBottom: 7,
    gap: 8,
  },
  tipIconWrapper: {
    width: 18,
    height: 18,
    borderRadius: 9,
    backgroundColor: 'rgba(230,255,63,0.15)',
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
    flex: 0.775,
    width: '100%',
    borderRadius: 12,
    alignSelf: 'center',
  },

  /* 하단 버튼 */
  footer: {
    paddingHorizontal: 20,
    paddingVertical: 14,
    backgroundColor: colors.background,
    borderTopWidth: 1,
    borderTopColor: '#1A2A4A',
  },
  uploadButton: {
    backgroundColor: ACCENT,
    borderRadius: 12,
    paddingVertical: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
  },
  uploadButtonText: {
    fontSize: 16,
    fontWeight: '700',
    color: '#0A0F1E',
  },
});
