import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  background: {
    flex: 1, // 배경 이미지가 화면 전체를 채움
  },
  logoContainer: {
    position: 'absolute',
    top: '20%',
    left: 0,
    right: 0,
    alignItems: 'center',
  },
  logoShadow: {
    position: 'absolute',
    top: 10,
    width: 220 * 1.3,
    height: 60 * 1.3,
    opacity: 0.1,
    tintColor: '#000',
  },
  logo: {
    width: 220 * 1.3,
    height: 60 * 1.3,
  },
  content: {
    position: 'absolute',
    bottom: '40%',
    left: 0,
    right: 0,
    paddingHorizontal: 24,
    gap: 16,
    alignItems: 'center',
  },
  hintText: {
    fontSize: 16,
    marginBottom: 4,
    textAlign: 'left',
  },
  hintNormal: {
    fontFamily: 'Pretendard-Regular',
    color: '#1A1A1A', // 진한 검정에 가까운 색
  },
  hintBold: {
    fontFamily: 'Pretendard-Bold',
    color: '#1A1A1A',
  },
});
