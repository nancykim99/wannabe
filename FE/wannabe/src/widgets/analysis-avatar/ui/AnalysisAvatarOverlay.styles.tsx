import { StyleSheet } from 'react-native';

//아바타 오버레이 스타일
export const styles = StyleSheet.create({
  container: {
    ...StyleSheet.absoluteFillObject, // 전체 화면(100%)을 덮어 가로/세로 비율 고정 (비디오 영역과 동기화)
    zIndex: 10,
    backgroundColor: 'transparent',
  },
});
