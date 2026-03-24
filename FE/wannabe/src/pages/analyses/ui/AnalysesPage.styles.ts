import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0f1b2a',
  },
  centered: {
    flex: 1,
    backgroundColor: '#0f1b2a',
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
    fontWeight: '700',
    fontSize: 14,
  },
  header: {
    paddingHorizontal: 35,
    paddingTop: 60,
    paddingBottom: 22,
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: '700',
    color: '#ffffff',
    marginBottom: 22,
  },
  nickname: {
    fontSize: 30,
    fontWeight: '900',
    color: '#DFFF00',
    lineHeight: 36,
  },
  greetingText: {
    fontSize: 30,
    fontWeight: '700',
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
    height: 140,
  },
  bottomFade: {
    position: 'absolute',
    left: 0,
    right: 0,
    height: 100,
  },
  toast: {
    position: 'absolute',
    left: 20,
    right: 20,
    backgroundColor: 'rgba(220,50,50,0.92)',
    borderRadius: 12,
    paddingVertical: 12,
    paddingHorizontal: 16,
  },
  toastText: {
    color: '#fff',
    fontSize: 14,
    fontWeight: '600',
    textAlign: 'center',
  },
});
