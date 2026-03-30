import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  container: {
    marginHorizontal: 35,
    marginBottom: 8,
    borderRadius: 10,
    height: 64,
    position: 'relative',
    backgroundColor: 'rgba(255,255,255,0.06)',
    borderWidth: 0.5,
    borderColor: 'rgba(255,255,255,0.08)',
    overflow: 'hidden',
  },
  miniRow: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    paddingHorizontal: 12,
  },
  thumbnail: {
    width: 44,
    height: 44,
    borderRadius: 8,
    overflow: 'hidden',
  },
  info: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  rank: {
    fontSize: 13,
    fontFamily: 'Pretendard-Black',
  },
  textGroup: {
    flex: 1,
  },
  title: {
    color: '#ffffff',
    fontSize: 13,
    fontFamily: 'Pretendard-Bold',
  },
  subtext: {
    color: 'rgba(255,255,255,0.5)',
    fontSize: 11,
    marginTop: 2,
  },
  heroLayer: {
    ...StyleSheet.absoluteFillObject,
  },
  heroBackground: {
    ...StyleSheet.absoluteFillObject,
  },
  heroGradient: {
    ...StyleSheet.absoluteFillObject,
  },
  heroBadge: {
    position: 'absolute',
    top: 12,
    right: 12,
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
  },
  heroBadgeText: {
    fontSize: 11,
    fontFamily: 'Pretendard-ExtraBold',
    letterSpacing: 0.5,
  },
  heroBottomContent: {
    position: 'absolute',
    bottom: 14,
    left: 14,
    right: 14,
  },
  heroRankText: {
    fontSize: 32,
    fontFamily: 'Pretendard-Black',
  },
  heroTypeLabel: {
    fontSize: 12,
    fontFamily: 'Pretendard-ExtraBold',
    letterSpacing: 1.5,
    color: 'rgba(255,255,255,0.7)',
    textTransform: 'uppercase',
    marginTop: 2,
  },
  heroFeedbackText: {
    fontSize: 12,
    color: 'rgba(255,255,255,0.85)',
    marginTop: 4,
  },
});
