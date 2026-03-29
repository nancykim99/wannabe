import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  // 탭바 전체 컨테이너: 가로 방향으로 3개 탭을 균등 배치
  container: {
    flexDirection: 'row',
    backgroundColor: '#EBEBEB',
    height: 105,
    alignItems: 'center',
    justifyContent: 'space-around',
    borderTopWidth: 0,
    // Android 그림자
    elevation: 8,
  },
  // 각 탭 버튼: 동일한 너비로 확장, 아이콘을 가운데 정렬
  tabButton: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    height: '100%',
  },
});
