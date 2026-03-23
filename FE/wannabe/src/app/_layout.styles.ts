import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  // 전체 화면을 채우는 최상위 컨테이너
  container: {
    flex: 1,
    backgroundColor: '#0A0F1E',
  },
  // Stack 화면 영역: BottomNavBar를 제외한 나머지 공간을 차지
  // overflow: 'hidden'으로 화면 콘텐츠가 네비바 영역까지 내려와 터치를 가로채지 않도록 차단
  stack: {
    flex: 1,
    overflow: 'hidden',
  },
});
