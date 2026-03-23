import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  item: {
    marginHorizontal: 35,
    height: 68,
    marginBottom: 10,
    overflow: 'hidden',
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
  title: {
    fontSize: 16,
    fontWeight: '700',
  },
  date: {
    fontSize: 12,
    fontWeight: '400',
    marginTop: 2,
  },
  badge: {
    width: 55,
    height: 24,
    borderRadius: 10,
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 1,
    borderTopColor: 'rgba(255,255,255,0.5)',
    borderLeftColor: 'rgba(255,255,255,0.3)',
    borderRightColor: 'rgba(0,0,0,0.12)',
    borderBottomColor: 'rgba(0,0,0,0.18)',
  },
  badgeText: {
    fontSize: 10,
    fontWeight: '700',
  },
  progressContainer: {
    gap: 4,
    minWidth: 60,
    alignItems: 'flex-end',
  },
  progressLabelRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  progressLabel: {
    fontSize: 10,
    fontWeight: '700',
  },
  progressTrack: {
    width: 60,
    height: 4,
    borderRadius: 2,
    overflow: 'hidden',
  },
  progressFill: {
    height: '100%',
    borderRadius: 2,
  },
  progressText: {
    fontSize: 10,
    fontWeight: '400',
  },
});
