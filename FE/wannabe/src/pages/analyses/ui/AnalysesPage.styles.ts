import { StyleSheet } from 'react-native';
import { colors } from '@/shared/constants/colors';

export const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.background,
  },
  centered: {
    flex: 1,
    backgroundColor: colors.background,
    alignItems: 'center',
    justifyContent: 'center',
  },
  errorText: {
    color: '#fff',
    fontSize: 16,
    marginBottom: 16,
  },
  retryButton: {
    paddingHorizontal: 24,
    paddingVertical: 10,
    backgroundColor: '#DFFF00',
    borderRadius: 10,
  },
  retryText: {
    color: '#000',
    fontFamily: 'Pretendard-Bold',
    fontSize: 14,
  },
  nickname: {
    fontSize: 30,
    fontFamily: 'Pretendard-Black',
    color: '#DFFF00',
    lineHeight: 36,
    marginTop: 12,
  },
  greetingText: {
    fontSize: 30,
    fontFamily: 'Pretendard-Bold',
    color: '#ffffff',
    lineHeight: 36,
  },
  listWrapper: {
    marginTop: 24,
    overflow: 'hidden',
  },
  listContent: {
    paddingTop: 8,
  },
  footerLoader: {
    paddingVertical: 16,
  },
  bottomBlur: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    height: 140,
  },
  toast: {
    position: 'absolute',
    left: 20,
    right: 20,
    backgroundColor: 'rgba(30,30,30,0.92)',
    borderRadius: 12,
    paddingVertical: 12,
    paddingHorizontal: 16,
  },
  toastText: {
    color: '#fff',
    fontSize: 14,
    fontFamily: 'Pretendard-SemiBold',
    textAlign: 'center',
  },
});
