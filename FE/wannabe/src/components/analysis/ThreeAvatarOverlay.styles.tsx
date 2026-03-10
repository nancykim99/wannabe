import { StyleSheet } from 'react-native';

// 3D 아바타 오버레이 스타일
export const styles = StyleSheet.create({
  container: {
    position: 'absolute',
    top: 0,
    right: 0,
    bottom: 0,
    width: '50%',
    zIndex: 2,
    backgroundColor: 'rgba(255, 255, 255, 0.27)', // 위치 확인용, 나중에 제거
  },
});
