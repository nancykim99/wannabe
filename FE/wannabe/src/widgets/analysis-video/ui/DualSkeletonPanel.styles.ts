import { StyleSheet } from 'react-native';

/**
 * DualSkeletonPanel 컴포넌트의 스타일 정의
 */
export const styles = StyleSheet.create({
  // 패널 전체 박스: 화면 우측 상단 즈음에 절대 배치되며, 어두운 반투명한 배경 적용
  panel: {
    position: 'absolute',
    top: 100,
    right: 8,
    width: 180,
    height: 250,
    backgroundColor: 'rgba(15, 23, 42, 0.55)',
    borderRadius: 12,
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 6,
    paddingVertical: 4,
    zIndex: 20,
  },
  // 스켈레톤을 표시하는 절반 영역 컨테이너: 패널의 남은 공간을 절반씩 분할
  halfBox: {
    flex: 1,
    alignItems: 'center',
  },
  // '나'와 '프로' 영역을 나누는 세로 구분선: 반투명 흰색 막대
  divider: {
    width: 1,
    height: '80%',
    backgroundColor: 'rgba(255, 255, 255, 0.15)',
  },
  // 스켈레톤 라벨('나', '프로') 텍스트 제목: 하단 여백 및 굵은 작은 흰색 폰트
  label: {
    color: '#fff',
    fontSize: 9,
    fontWeight: 'bold',
    marginBottom: 2,
  },
});
