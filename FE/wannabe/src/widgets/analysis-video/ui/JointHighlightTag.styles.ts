import { StyleSheet } from 'react-native';

/**
 * JointHighlightTag 컴포넌트의 스타일 정의
 */
export const styles = StyleSheet.create({
  // 태그 부모 박스: 경고 메시지를 표시하기 위해 약간 투명한 붉은 배경과 타원형 디자인 적용
  tag: {
    position: 'absolute',
    backgroundColor: 'rgba(239, 68, 68, 0.9)',
    paddingHorizontal: 14,
    paddingVertical: 6,
    borderRadius: 10,
    zIndex: 50,
    minWidth: 120,
    alignItems: 'center',
  },
  // 태그 텍스트: 선명한 흰색 폰트로 강조
  tagText: {
    color: '#fff',
    fontSize: 13,
    fontWeight: 'bold',
  },
});
