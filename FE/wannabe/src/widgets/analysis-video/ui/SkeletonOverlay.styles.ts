import { StyleSheet } from 'react-native';

export const overlayStyles = StyleSheet.create({
  card: {
    position: 'absolute',
    right: 12,
    top: '20%',
    minWidth: 140,
    backgroundColor: 'rgba(30, 30, 40, 0.75)',
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    gap: 4,
    borderWidth: 0.5,
    borderColor: 'rgba(255,255,255,0.1)',
  },
  headerRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  headerLabel: {
    color: '#FFFFFF',
    fontSize: 14,
    fontFamily: 'Pretendard-Bold',
  },
  headerValue: {
    color: '#22D3EE',
    fontSize: 14,
    fontFamily: 'Pretendard-Bold',
  },
  divider: {
    height: 0.5,
    backgroundColor: 'rgba(255,255,255,0.2)',
    marginVertical: 4,
  },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  rowLabel: {
    color: 'rgba(255,255,255,0.85)',
    fontSize: 14,
    fontFamily: 'Pretendard-Medium',
  },
  rowValue: {
    fontSize: 14,
    fontFamily: 'Pretendard-Bold',
    marginLeft: 8,
  },
  feedbackText: {
    color: 'rgba(255,255,255,0.7)',
    fontSize: 13,
    fontFamily: 'Pretendard-Regular',
    marginTop: 2,
  },
  legendBox: {
    position: 'absolute',
    top: 60, // 상태바/안전영역 고려, 필요에 따라 조정
    alignSelf: 'center',
    flexDirection: 'row',
    backgroundColor: 'rgba(0, 0, 0, 0.55)',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    gap: 16,
  },
  legendItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  legendDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
  },
  legendText: {
    color: '#FFFFFF',
    fontSize: 14,
    fontFamily: 'Pretendard-SemiBold',
  },
});
