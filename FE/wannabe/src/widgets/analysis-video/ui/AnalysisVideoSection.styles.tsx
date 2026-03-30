import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  videoArea: {
    position: 'relative',
    width: '100%',
    aspectRatio: 9 / 16,
    backgroundColor: '#000',
    overflow: 'hidden',
  },
  phaseTabsOverlay: {
    position: 'absolute',
    right: 16,
    bottom: 5,
    left: 16,
  },
  videoCard: {
    flex: 1,
    backgroundColor: '#000000ff',
    position: 'relative',
  },
  video: {
    width: '100%',
    height: '100%',
  },
  overlay: {
    ...StyleSheet.absoluteFillObject,
  },
  centerIndicator: {
    position: 'absolute',
    top: '50%',
    left: '50%',
    transform: [{ translateX: -24 }, { translateY: -24 }],
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: 'rgba(0, 0, 0, 0.35)',
    justifyContent: 'center',
    alignItems: 'center',
    zIndex: 20,
  },
  rateDropdownWrapper: {
    position: 'absolute',
    top: 40,
    right: 16,
    zIndex: 50,
    alignItems: 'flex-end',
  },
  rateDropdownButton: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: '#c5f358ff',
    justifyContent: 'center',
    alignItems: 'center',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.3,
    shadowRadius: 3,
    elevation: 4,
  },
  rateDropdownText: {
    color: '#000000',
    fontFamily: 'Pretendard-Bold',
    fontSize: 14,
  },
  rateMenuList: {
    marginTop: 8,
    backgroundColor: 'rgba(0,0,0,0.7)',
    borderRadius: 8,
    paddingVertical: 8,
    paddingHorizontal: 4,
    alignItems: 'center',
    minWidth: 50,
  },
  rateMenuItem: {
    paddingVertical: 8,
    width: '100%',
    alignItems: 'center',
  },
  rateMenuText: {
    color: '#FFFFFF',
    fontSize: 14,
    fontFamily: 'Pretendard-SemiBold',
  },
  rateMenuTextActive: {
    color: '#c5f358ff',
  },
});
