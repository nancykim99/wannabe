import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  container: {
    marginHorizontal: 35,
    height: 200,
    borderRadius: 16,
    overflow: 'hidden',
    marginBottom: 8,
  },
  background: {
    ...StyleSheet.absoluteFillObject,
  },
  gradient: {
    ...StyleSheet.absoluteFillObject,
  },
  badge: {
    position: 'absolute',
    top: 12,
    right: 12,
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
  },
  badgeText: {
    fontSize: 11,
    fontFamily: 'Pretendard-ExtraBold',
    letterSpacing: 0.5,
  },
  playHint: {
    position: 'absolute',
    top: 12,
    left: 12,
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: 'rgba(255,255,255,0.2)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  playHintIcon: {
    fontSize: 12,
    color: '#fff',
  },
  bottomContent: {
    position: 'absolute',
    bottom: 14,
    left: 14,
    right: 14,
  },
  rankText: {
    fontSize: 32,
    fontFamily: 'Pretendard-Black',
  },
  typeLabel: {
    fontSize: 12,
    fontFamily: 'Pretendard-ExtraBold',
    letterSpacing: 1.5,
    color: 'rgba(255,255,255,0.7)',
    textTransform: 'uppercase',
    marginTop: 2,
  },
  feedbackText: {
    fontSize: 12,
    color: 'rgba(255,255,255,0.85)',
    marginTop: 4,
  },
});
