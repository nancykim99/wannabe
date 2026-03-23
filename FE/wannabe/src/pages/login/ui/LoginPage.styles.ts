import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  background: {
    flex: 1, // 배경 이미지가 화면 전체를 채움
  },
  content: {
    position: 'absolute', // 배경 이미지 위에 띄워서 배치
    bottom: 0,
    left: 0,
    right: 0,
    paddingHorizontal: 24,
    gap: 16, // 안내 텍스트와 버튼 사이 간격
  },
  hintText: {
    fontSize: 16,
    marginBottom: 4,
    textAlign: 'left',
  },
  hintNormal: {
    fontWeight: '400',
    color: '#1A1A1A', // 진한 검정에 가까운 색
  },
  hintBold: {
    fontWeight: '700',
    color: '#1A1A1A',
  },
});
