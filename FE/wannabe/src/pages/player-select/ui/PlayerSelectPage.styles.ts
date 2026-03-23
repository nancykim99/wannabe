import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  // 전체 화면을 채우는 최상위 컨테이너
  container: {
    flex: 1,
    position: 'relative',
    backgroundColor: '#0A0F1E',
  },
  // 카드 목록과 subtitle을 화면 중앙에 배치
  content: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    justifyContent: 'center',
    paddingBottom: 80, // 하단 버튼 영역 확보
    zIndex: 1,
  },
  subtitle: {
    fontSize: 16,
    fontWeight: '500',
    color: '#FFFFFF',
    textAlign: 'center',
    marginBottom: 28,
  },
  // 하단 고정 버튼 영역
  footer: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    paddingHorizontal: 20,
    paddingTop: 20,
    zIndex: 2,
  },
  nextButton: {
    backgroundColor: '#E6FF3F',
    borderRadius: 12,
    paddingVertical: 18,
    alignItems: 'center',
  },
  nextButtonText: {
    fontSize: 18,
    fontWeight: '700',
    color: '#0A0F1E',
  },
});
