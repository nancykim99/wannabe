import { StyleSheet } from 'react-native';

/**
 * PhaseWarningAlert 컴포넌트의 스타일 정의
 */
export const styles = StyleSheet.create({
  // 경고 알림 카드: 화면 우측 중앙에 배치되며 강렬한 붉은색 배경과 테두리를 가짐
  card: {
    position: 'absolute',
    top: '40%',
    right: 20,
    backgroundColor: 'rgba(239, 68, 68, 0.95)',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderRadius: 8,
    maxWidth: 220,
    zIndex: 20,
    borderWidth: 1,
    borderColor: '#fca5a5',
  },
  // 알림 텍스트: 흰색 굵은 폰트로 가독성을 높임
  text: {
    color: '#fff',
    fontWeight: 'bold',
    fontSize: 14,
    lineHeight: 22,
  },
});
