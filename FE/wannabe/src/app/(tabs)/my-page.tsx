import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useAuthStore } from '@/shared/store/authStore';
import OverlayHeader from '@/shared/ui/header/OverlayHeader';
import { colors } from '@/shared/constants/colors';

export default function MyPageScreen() {
  const logout = useAuthStore((s) => s.logout);

  return (
    <View style={styles.container}>
      <OverlayHeader title="마이페이지" />
      <View style={styles.center}>
        <Pressable style={styles.logoutButton} onPress={() => void logout()}>
          <Text style={styles.logoutText}>로그아웃</Text>
        </Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: colors.background,
  },
  center: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 24,
  },
  logoutButton: {
    minWidth: 160,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 20,
    paddingVertical: 14,
    borderRadius: 12,
    backgroundColor: '#DFFF00',
  },
  logoutText: {
    color: '#000000',
    fontSize: 15,
    fontFamily: 'Pretendard-Bold',
  },
});
