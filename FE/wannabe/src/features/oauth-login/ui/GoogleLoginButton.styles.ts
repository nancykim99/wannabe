import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  button: {
    flexDirection: 'row', // 로고와 텍스트를 가로로 배치
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#FFFFFF', // 흰 배경
    borderRadius: 8,
    width: 300,
    height: 45,
    alignSelf: 'center', // 버튼 자체를 가로 중앙 정렬
  },
  buttonDisabled: {
    opacity: 0.5, // 비활성화 시 흐리게 표시
  },
  logo: {
    width: 20,
    height: 20,
    position: 'absolute', // 버튼 안에서 절대 위치
    left: 24, // 버튼 왼쪽 끝에 고정
  },
  label: {
    fontSize: 15,
    fontFamily: 'Pretendard-Medium',
    color: '#3C4043',
  },
});
