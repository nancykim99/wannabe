import { StyleSheet } from 'react-native';

/**
 * PhaseRadarChart 컴포넌트의 스타일 정의
 */
export const styles = StyleSheet.create({
  // 차트 컨테이너: 화면 우측 하단 즈음에 배치, 어두운 반투명 배경과 둥근 테두리 적용
  container: {
    position: 'absolute',
    bottom: 120, // 탐색 바(seek bar) 위쪽에 위치
    right: 20,
    backgroundColor: 'rgba(15, 23, 42, 0.8)',
    padding: 12,
    borderRadius: 12,
    alignItems: 'center',
    zIndex: 20,
  },
  // 차트 제목 텍스트: 흰색의 대문자 스타일
  title: {
    color: '#fff',
    fontSize: 12,
    fontWeight: 'bold',
    marginBottom: 4,
    textTransform: 'uppercase',
  },
  // 스키아 캔버스를 감싸는 박스: 고정된 크기 부여 (CHART_SIZE와 동일)
  chartBox: {
    width: 120,
    height: 120,
  },
});
