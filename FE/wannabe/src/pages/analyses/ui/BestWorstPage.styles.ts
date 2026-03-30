import { StyleSheet } from 'react-native';
import { colors } from '@/shared/constants/colors';

export const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.background,
  },
  content: {
    paddingTop: 12,
    paddingBottom: 40,
  },
  section: {
    marginBottom: 24,
    gap: 8,
  },
  sectionLabel: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginHorizontal: 35,
    marginBottom: 4,
  },
  sectionDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  bestDot: {
    backgroundColor: '#DFFF00',
  },
  worstDot: {
    backgroundColor: '#FF4B4B',
  },
  sectionTitle: {
    color: '#DFFF00',
    fontSize: 18,
    fontFamily: 'Pretendard-ExtraBold',
  },
  worstTitle: {
    color: '#FF4B4B',
  },
  centered: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 24,
  },
  errorText: {
    color: '#ffffff',
    fontSize: 16,
    textAlign: 'center',
  },
  retryButton: {
    marginTop: 12,
    borderRadius: 10,
    paddingHorizontal: 16,
    paddingVertical: 10,
    backgroundColor: '#DFFF00',
  },
  retryText: {
    color: '#000000',
    fontSize: 14,
    fontFamily: 'Pretendard-Bold',
  },
});
