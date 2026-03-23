import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  button: {
    flexDirection: 'row',       // 아이콘과 텍스트를 가로로 배치
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#FFFFFF', // 흰 배경
    borderWidth: 1,
    borderColor: '#DADCE0',     // 구글 스타일 연회색 테두리
    borderRadius: 8,
    paddingVertical: 14,
    paddingHorizontal: 24,
    gap: 12,                    // 아이콘과 텍스트 사이 간격
  },
  iconContainer: {
    flexDirection: 'row',       // G, o, o, g, l, e 가로 배치
  },
  // Google 브랜드 4색
  iconBlue: {
    fontSize: 18,
    fontWeight: '700',
    color: '#4285F4',
  },
  iconRed: {
    fontSize: 18,
    fontWeight: '700',
    color: '#EA4335',
  },
  iconYellow: {
    fontSize: 18,
    fontWeight: '700',
    color: '#FBBC05',
  },
  iconGreen: {
    fontSize: 18,
    fontWeight: '700',
    color: '#34A853',
  },
  label: {
    fontSize: 16,
    fontWeight: '500',
    color: '#3C4043', // 구글 스타일 다크 그레이
  },
});
