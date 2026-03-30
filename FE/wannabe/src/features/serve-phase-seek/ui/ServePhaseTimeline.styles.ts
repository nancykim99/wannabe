import { StyleSheet } from 'react-native';

const ACTIVE_COLOR = '#E6FF3F';
const INACTIVE_COLOR = 'rgba(109, 110, 114, 0.9)';
const ACTIVE_TEXT_COLOR = 'rgba(255, 255, 255, 0.88)';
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
  // segmentRow, segmentTrack 등 기존 상단 분리형 진행바에 쓰이던 잔여 스타일 블록 삭제

  labelRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  labelButton: {
    flex: 1,
    minWidth: 98,
    paddingHorizontal: 24,
    paddingVertical: 10,
    borderRadius: 10,
    backgroundColor: INACTIVE_COLOR,
    alignItems: 'center',
    justifyContent: 'center',
  },
  activeLabelButton: {
    backgroundColor: ACTIVE_COLOR,
  },
  labelText: {
    fontSize: 12,
    fontFamily: 'Pretendard-Bold',
    color: INACTIVE_TEXT_COLOR,
    textShadowColor: '#000',
    textShadowOffset: { width: 1, height: 1 },
    textShadowRadius: 1,
  },
  activeLabelText: {
    color: ACTIVE_TEXT_COLOR,
  },
});
