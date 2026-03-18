import { StyleSheet } from 'react-native';

const ACTIVE_COLOR = '#E6FF3F';
const INACTIVE_COLOR = 'rgba(109, 110, 114, 0.9)';
const ACTIVE_TEXT_COLOR = '#1B1D21';
const INACTIVE_TEXT_COLOR = 'rgba(255, 255, 255, 0.88)';

export const styles = StyleSheet.create({
  container: {
    width: '100%',
    paddingHorizontal: 4,
    paddingVertical: 12,
  },
  timelineWrapper: {
    width: '100%',
  },
  segmentRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 22,
  },
  segmentTrack: {
    flexDirection: 'row',
    height: 8,
    borderRadius: 999,
    overflow: 'hidden',
    backgroundColor: INACTIVE_COLOR,
  },
  segmentEqualWidth: {
    flex: 1,
  },
  segmentGap: {
    marginRight: 10,
  },
  segmentFill: {
    backgroundColor: ACTIVE_COLOR,
  },
  labelRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  labelButton: {
    minWidth: 98,
    paddingHorizontal: 18,
    paddingVertical: 12,
    borderRadius: 999,
    backgroundColor: INACTIVE_COLOR,
    alignItems: 'center',
    justifyContent: 'center',
  },
  activeLabelButton: {
    backgroundColor: ACTIVE_COLOR,
  },
  labelText: {
    fontSize: 16,
    fontWeight: '700',
    color: INACTIVE_TEXT_COLOR,
  },
  activeLabelText: {
    color: ACTIVE_TEXT_COLOR,
  },
});
