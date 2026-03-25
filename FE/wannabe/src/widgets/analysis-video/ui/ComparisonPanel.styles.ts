import { StyleSheet } from 'react-native';

/**
 * ComparisonPanel 컴포넌트의 스타일 정의
 */
export const styles = StyleSheet.create({
  // 전체 패널 영역: 화면 좌측 상단에 위치하며 반투명한 어두운 배경과 둥근 테두리 적용
  panel: {
    position: 'absolute',
    left: 0,
    top: 0,
    backgroundColor: 'rgba(15, 23, 42, 0.88)',
    borderTopRightRadius: 16,
    borderBottomRightRadius: 16,
    padding: 12,
    zIndex: 30,
  },
  // 패널 상단 헤더: 페이즈 이름과 경고 배지의 수평 배치
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  // 페이즈(단계) 이름 텍스트: 흰색의 굵은 폰트
  phaseName: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  // 관절 경고 배지: 노란색 텍스트와 붉은 반투명 배경으로 강조
  alertBadge: {
    color: '#fbbf24',
    fontSize: 13,
    fontWeight: 'bold',
    backgroundColor: 'rgba(239, 68, 68, 0.3)',
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 6,
  },
  // 스켈레톤 캔버스가 렌더링되는 영역 박스: 어두운 배경과 둥근 모서리
  canvasBox: {
    backgroundColor: 'rgba(0, 0, 0, 0.3)',
    borderRadius: 12,
    padding: 8,
    marginBottom: 10,
    alignItems: 'center',
  },
  // 범례(나 vs 프로) 영역: 가로 배치 및 수직 중앙 정렬
  legendRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 4,
  },
  // 범례에 사용되는 원형 점
  dot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    marginRight: 4,
  },
  // 범례 텍스트: 반투명한 흰색 폰트
  legendText: {
    color: 'rgba(255,255,255,0.7)',
    fontSize: 10,
  },
  // 하단 점수 목록을 감싸는 ScrollView 영역: 남은 공간 모두 차지
  scoreList: {
    flex: 1,
  },
  // 각 관절 점수 항목의 행: 가로 배치, 패딩 및 모서리 둥글게
  scoreRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 4,
    paddingHorizontal: 4,
    borderRadius: 6,
  },
  // 타겟(경고) 관절 행의 강조 효과 배경
  scoreRowHighlight: {
    backgroundColor: 'rgba(239, 68, 68, 0.15)',
  },
  // 관절명 텍스트: 반투명 흰색의 고정된 너비
  scoreName: {
    color: 'rgba(255,255,255,0.8)',
    fontSize: 11,
    width: 65,
  },
  // 타겟 관절명 강조 효과: 폰트를 굵은 노란색으로 변경
  scoreNameHighlight: {
    color: '#fbbf24',
    fontWeight: 'bold',
  },
  // 점수 게이지 바의 배경: 반투명한 흰색
  barBg: {
    flex: 1,
    height: 8,
    backgroundColor: 'rgba(255,255,255,0.1)',
    borderRadius: 4,
    marginHorizontal: 6,
    overflow: 'hidden',
  },
  // 실제 점수가 채워지는 바 영역
  barFill: {
    height: '100%',
    borderRadius: 4,
  },
  // 점수 값 텍스트: 우측 정렬된 숫자
  scoreValue: {
    color: 'rgba(255,255,255,0.7)',
    fontSize: 11,
    width: 38,
    textAlign: 'right',
  },
  // 타겟 관절 점수 값 강조: 폰트를 굵은 노란색으로 변경
  scoreValueHighlight: {
    color: '#fbbf24',
    fontWeight: 'bold',
  },
});
