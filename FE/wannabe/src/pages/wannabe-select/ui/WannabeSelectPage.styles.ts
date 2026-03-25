import { StyleSheet } from 'react-native';
import { colors } from '@/shared/constants/colors';

export const styles = StyleSheet.create({
  container: {
    flex: 1,
    position: 'relative',
    backgroundColor: colors.background,
  },
  content: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    justifyContent: 'center',
    paddingBottom: 80,
    zIndex: 1,
  },
  subtitle: {
    fontSize: 16,
    fontWeight: '500',
    color: colors.white,
    textAlign: 'center',
    marginBottom: 28,
  },
  footer: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    paddingHorizontal: 20,
    paddingTop: 20,
    zIndex: 2,
  },
  analyzeButton: {
    backgroundColor: colors.accent,
    borderRadius: 12,
    paddingVertical: 18,
    alignItems: 'center',
  },
  analyzeButtonText: {
    fontSize: 18,
    fontWeight: '700',
    color: colors.background,
  },
  loader: {
    flex: 1,
  },
});
