import { StyleSheet } from 'react-native';

/**
 * ScoreBadge 컴포넌트의 스타일 정의
 */
export const styles = StyleSheet.create({
  // 배지 최상위 컨테이너: 배속 드롭다운 아래, 우측에 절대 위치
  container: {
    position: 'absolute',
    top: 70, // 속도 드롭다운 아래
    right: 20,
    alignItems: 'flex-end',
    gap: 8,
    zIndex: 20,
  },
  // 점수를 감싸는 원형 테두리 영역: 반투명 어두운 배경에 원형 형태 디자인
  scoreCircle: {
    width: 64,
    height: 64,
    borderRadius: 32,
    borderWidth: 4,
    backgroundColor: 'rgba(15, 23, 42, 0.7)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  // 점수 수치 텍스트: 흰색의 크고 굵은 폰트
  scoreText: {
    color: '#fff',
    fontSize: 20,
    fontWeight: 'bold',
  },
  // 피드백 메시지 박스 영역: 점수 아래 나타나는 어두운 툴팁 형태의 상자
  feedbackBox: {
    backgroundColor: 'rgba(15, 23, 42, 0.8)',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderRadius: 12,
    maxWidth: 200,
  },
  // 피드백 메시지 텍스트: 보기 편한 줄간격의 구조
  feedbackText: {
    color: '#fff',
    fontSize: 14,
    lineHeight: 20,
  },
});
