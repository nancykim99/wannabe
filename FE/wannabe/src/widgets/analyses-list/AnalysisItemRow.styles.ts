import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  shadowWrapper: {
    marginHorizontal: 35,
    height: 68,
    marginBottom: 30,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.35,
    shadowRadius: 8,
    elevation: 6,
  },
  firstItem: {
    borderRadius: 15,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.25)',
  },
  normalItem: {
    borderRadius: 10,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.18)',
  },
  item: {
    height: 68,
    marginBottom: 20,
    marginHorizontal: 35,
    borderRadius: 10,
    overflow: 'hidden',
  },
  touchable: {
    flex: 1,
  },
  content: {
    flex: 1,
    paddingHorizontal: 15,
    paddingVertical: 10,
    justifyContent: 'center',
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 23,
  },
  thumbnail: {
    width: 37,
    height: 37,
    borderRadius: 18.5,
    backgroundColor: 'rgba(255,255,255,0.3)',
  },
  info: {
    flex: 1,
  },
  progressContainer: {
    minWidth: 72,
    alignItems: 'flex-end',
    gap: 6,
  },
  progressTrack: {
    width: 60,
    height: 8,
    borderRadius: 999,
    overflow: 'hidden',
  },
  progressFill: {
    height: '100%',
    borderRadius: 999,
  },
  progressText: {
    fontSize: 11,
    fontFamily: 'Pretendard-Bold',
  },
  title: {
    fontSize: 18,
    fontFamily: 'Pretendard-Bold',
  },
  date: {
    fontSize: 13,
    fontFamily: 'Pretendard-Regular',
    marginTop: 2,
  },
  badge: {
    height: 24,
    borderRadius: 10,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 8,
    borderWidth: 1,
    borderTopColor: 'rgba(255,255,255,0.5)',
    borderLeftColor: 'rgba(255,255,255,0.3)',
    borderRightColor: 'rgba(0,0,0,0.12)',
    borderBottomColor: 'rgba(0,0,0,0.18)',
  },
  badgeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
  },
  badgeText: {
    fontSize: 10,
    fontFamily: 'Pretendard-Bold',
  },
});
