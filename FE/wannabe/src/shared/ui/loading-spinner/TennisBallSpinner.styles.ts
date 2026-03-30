import { StyleSheet } from 'react-native';

export const styles = StyleSheet.create({
  container: {
    alignItems: 'center',
    justifyContent: 'center',
  },
  row: {
    flexDirection: 'row',
    alignItems: 'flex-end',
    gap: 16,
  },
  ballWrapper: {
    alignItems: 'center',
    height: 100,
    justifyContent: 'flex-end',
  },
  ball: {
    alignItems: 'center',
    justifyContent: 'center',
    overflow: 'hidden',
  },
  shadow: {
    backgroundColor: '#000',
    marginTop: 4,
  },
  message: {
    marginTop: 16,
    color: '#ffffff',
    fontSize: 14,
    fontFamily: 'Pretendard-Medium',
    textAlign: 'center',
  },
});
