import { StyleSheet } from 'react-native';

/**
 * SimilarityPanel 컴포넌트의 스타일 정의
 */
export const styles = StyleSheet.create({
  // 전체 패널 영역: 화면 우측, DualSkeletonPanel 아래쪽 부근에 위치
  panel: {
    position: 'absolute',
    top: 358,
    right: 8,
    width: 180,
    height: 250,
    backgroundColor: 'rgba(15, 23, 42, 0.55)',
    borderRadius: 14,
    paddingVertical: 12,
    paddingHorizontal: 14,
    zIndex: 20,
  },
  // 패널 상단 상태바/헤더: 페이즈명과 등급 텍스트 좌우 배치
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 10,
  },
  // 현재 페이즈 이름 텍스트: 흰색의 굵은 폰트
  phaseText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  // 전체 등급(양호, 보통, 나쁨) 텍스트 명찰
  gradeText: {
    fontSize: 16,
    fontWeight: 'bold',
  },
  // 관절별 막대 그래프 목록 컨테이너: 균등하게 리스트를 뿌려줌
  barList: {
    flex: 1,
    justifyContent: 'space-evenly',
  },
  // 각 관절 데이터 하나의 행(row): 가로 구조에 간격 포함
  barRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  // 막대 좌측 관절 이름 라벨: 연한 텍스트로 고정된 크기 부여
  barLabel: {
    color: '#cbd5e1',
    fontSize: 11,
    width: 56,
  },
  // 막대의 뒤쪽 깔리는 궤도선 (빈 막대): 살짝 투명하게 배경 처리
  barTrack: {
    flex: 1,
    height: 8,
    backgroundColor: 'rgba(255, 255, 255, 0.1)',
    borderRadius: 4,
    overflow: 'hidden',
  },
  // 점수에 따라 실제로 채워지는 막대 그래프 영역
  barFill: {
    height: '100%',
    borderRadius: 4,
  },
  // 막대 우측 실제 수치 텍스트: 우측 정렬된 흰색 굵은 작은 글씨
  barValue: {
    color: '#fff',
    fontSize: 11,
    fontWeight: '600',
    width: 36,
    textAlign: 'right',
  },
});
