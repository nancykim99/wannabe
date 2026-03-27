import { StyleSheet } from 'react-native';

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
  // segmentRow, segmentTrack 등 기존 상단 분리형 진행바에 쓰이던 잔여 스타일 블록 삭제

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
    // 프로그레스 바(Fill)가 내부에서만 차오르도록 경계를 안으로 제한
    position: 'relative',
    overflow: 'hidden',
  },
  labelFill: {
    position: 'absolute',
    left: 0,
    top: 0,
    bottom: 0,
    // 자식 컴포넌트인 이 Fill 뷰는 퍼센티지(%) width 값을 화면에서 동적으로 주입받습니다.
  },
  activeLabelButton: {
    // 배경색상은 labelFill이 역할을 대신 수행하므로 제거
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
