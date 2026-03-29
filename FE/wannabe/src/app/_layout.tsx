import { useEffect } from 'react';
import { StyleSheet, View } from 'react-native';
import { Stack, useRouter, useSegments } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useFonts } from 'expo-font';
import * as SplashScreen from 'expo-splash-screen';
import BottomNavBar from '@/shared/ui/bottom-nav/BottomNavBar';
import { useAuthStore } from '@/shared/store/authStore';
import { colors } from '@/shared/constants/colors';
import { fonts } from '@/shared/constants/fonts';

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.background },
  stack: { flex: 1, overflow: 'hidden' },
});

SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  const { isLoggedIn, isInitialized, initAuth } = useAuthStore();
  const segments = useSegments();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const onLoginScreen = segments[0] === 'login';
  const [fontsLoaded] = useFonts(fonts);

  useEffect(() => {
    if (fontsLoaded) SplashScreen.hideAsync();
  }, [fontsLoaded]);

  useEffect(() => {
    initAuth();
  }, [initAuth]);

  useEffect(() => {
    if (!isInitialized) return;
    if (isLoggedIn && onLoginScreen) {
      router.replace('/analyses');
      return;
    }
    if (!isLoggedIn && !onLoginScreen) {
      router.replace('/login');
    }
  }, [isInitialized, isLoggedIn, onLoginScreen, router]);

  if (!fontsLoaded || !isInitialized || (isLoggedIn && onLoginScreen)) return null;

  return (
    <View style={styles.container}>
      <View style={[styles.stack, onLoginScreen && { paddingBottom: insets.bottom }]}>
        <Stack
          screenOptions={{
            headerShown: false,
            contentStyle: { backgroundColor: colors.background },
            animation: 'none',
          }}
        >
          <Stack.Screen name="index" />
          <Stack.Screen name="login/index" />
          <Stack.Screen name="(tabs)" />
          <Stack.Screen name="analyses/index" />
          <Stack.Screen name="analyses/[analysisId]/index" />
          <Stack.Screen name="analyses/[analysisId]/[itemId]" />
          <Stack.Screen name="player-select/index" />
          <Stack.Screen name="wannabe-select/index" />
        </Stack>
      </View>
      {/* 로그인 화면에서는 탭바 숨김 */}
      {segments[0] !== 'login' && <BottomNavBar />}
    </View>
  );
}
