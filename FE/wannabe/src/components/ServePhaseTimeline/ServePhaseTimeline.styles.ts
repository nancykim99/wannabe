import { StyleSheet } from 'react-native';

const ACTIVE_COLOR = '#D7FF3F';
const INACTIVE_LINE_COLOR = 'rgba(255, 255, 255, 0.35)';
const DOT_COLOR = '#D7FF3F';
const INACTIVE_TEXT_COLOR = 'rgba(255, 255, 255, 0.85)';

export const styles = StyleSheet.create({
  container: {
    width: '100%',
    paddingHorizontal: 20,
    paddingVertical: 12,
  },
  timelineWrapper: {
    width: '100%',
  },
  segmentRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
  },
  segmentPressable: {
    flex: 1,
  },
  segmentTop: {
    flexDirection: 'row',
    alignItems: 'center',
    minHeight: 20,
  },
  dot: {
    width: 14,
    height: 14,
    borderRadius: 999,
    backgroundColor: DOT_COLOR,
    flexShrink: 0,
  },
  line: {
    flex: 1,
    height: 2,
    marginHorizontal: 6,
    backgroundColor: INACTIVE_LINE_COLOR,
  },
  activeLine: {
    backgroundColor: ACTIVE_COLOR,
  },
  segmentBottom: {
    marginTop: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  labelText: {
    fontSize: 18,
    fontWeight: '700',
    color: INACTIVE_TEXT_COLOR,
  },
  activeLabelText: {
    color: ACTIVE_COLOR,
  },
  lastDotWrapper: {
    justifyContent: 'flex-start',
    alignItems: 'center',
    paddingTop: 0,
  },
});
