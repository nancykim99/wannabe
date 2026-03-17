import { StyleSheet } from 'react-native';

const ACTIVE_COLOR = '#D7FF3F';
const INACTIVE_COLOR = 'rgba(99, 99, 99, 1)';
const INACTIVE_TEXT_COLOR = 'rgba(255, 255, 255, 0.8)';

const POINT_SIZE = 14;
const POINT_RADIUS = POINT_SIZE / 2;

export const styles = StyleSheet.create({
  container: {
    width: '100%',
    paddingHorizontal: 20,
    paddingVertical: 12,
  },
  timelineWrapper: {
    position: 'relative',
    width: '100%',
    paddingTop: 8,
  },
  baseTrack: {
    position: 'absolute',
    top: 15,
    left: POINT_RADIUS,
    right: POINT_RADIUS,
    height: 2,
    backgroundColor: INACTIVE_COLOR,
  },
  activeTrack: {
    position: 'absolute',
    top: 15,
    left: POINT_RADIUS,
    height: 2,
    backgroundColor: ACTIVE_COLOR,
  },
  pointRow: {
    position: 'relative',
    height: POINT_SIZE,
  },
  point: {
    width: POINT_SIZE,
    height: POINT_SIZE,
    borderRadius: POINT_RADIUS,
    backgroundColor: INACTIVE_COLOR,
  },
  pointAbsolute: {
    position: 'absolute',
    top: 0,
    marginLeft: -POINT_RADIUS,
  },
  activePoint: {
    backgroundColor: ACTIVE_COLOR,
  },
  labelRow: {
    flexDirection: 'row',
    marginTop: 18,
  },
  labelItem: {
    flex: 1,
    alignItems: 'center',
    paddingVertical: 8,
  },
  touchOverlay: {
    ...StyleSheet.absoluteFillObject,
    flexDirection: 'row',
  },
  touchSegment: {
    flex: 1,
  },
  labelText: {
    fontSize: 18,
    fontWeight: '700',
    color: INACTIVE_TEXT_COLOR,
  },
  activeLabelText: {
    color: ACTIVE_COLOR,
  },
});
