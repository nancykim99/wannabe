import { StyleSheet } from 'react-native';

export const overlayStyles = StyleSheet.create({
  card: {
    position: 'absolute',
    right: 10,
    top: '50%',
    minWidth: 150,
    backgroundColor: 'rgba(30, 30, 40, 0.75)',
    borderRadius: 12,
    paddingHorizontal: 14,
    paddingVertical: 12,
    gap: 6,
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
    fontSize: 18,
    fontWeight: '700',
  },
  headerValue: {
    color: '#22D3EE',
    fontSize: 18,
    fontWeight: '700',
  },
  divider: {
    height: 0.5,
    backgroundColor: 'rgba(255,255,255,0.2)',
    marginVertical: 2,
  },
  row: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  rowLabel: {
    color: 'rgba(255,255,255,0.85)',
    fontSize: 18,
    fontWeight: '500',
  },
  rowValue: {
    fontSize: 18,
    fontWeight: '700',
    marginLeft: 12,
  },
  feedbackText: {
    color: 'rgba(255,255,255,0.7)',
    fontSize: 18,
    fontWeight: '400',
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
    fontWeight: '600',
  },
});
