import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0f1b2a',
  },
  content: {
    paddingTop: 12,
    paddingBottom: 40,
  },
  header: {
    paddingHorizontal: 35,
    marginBottom: 24,
    gap: 6,
  },
  title: {
    color: '#ffffff',
    fontSize: 28,
    fontWeight: '800',
  },
  subtitle: {
    color: 'rgba(255,255,255,0.72)',
    fontSize: 18,
    fontWeight: '600',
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
    fontWeight: '800',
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
    fontWeight: '700',
  },
});
