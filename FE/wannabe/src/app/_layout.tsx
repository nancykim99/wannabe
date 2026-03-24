import { useEffect } from 'react';
import { StyleSheet, View } from 'react-native';
import { Stack } from 'expo-router';
import BottomNavBar from '@/shared/ui/bottom-nav/BottomNavBar';
import { useAuthStore } from '@/shared/store/authStore';

// ⚠️ 개발 편의용 주석 — 인증 가드 활성화 시 아래 주석 해제
// import { Stack, useRouter, useSegments } from 'expo-router';

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0A0F1E' },
  stack: { flex: 1, overflow: 'hidden' },
});

export default function RootLayout() {
  const { initAuth } = useAuthStore();

  // ⚠️ 개발 편의용 주석 — 인증 가드 활성화 시 아래 주석 해제
  // const { isLoggedIn, isInitialized, initAuth } = useAuthStore();
  // const segments = useSegments();
  // const router = useRouter();

  // 앱 시작 시 AsyncStorage에서 로그인 상태 복원

  useEffect(() => {
    initAuth();
  }, []);

  // ⚠️ 개발 편의용 주석 — 인증 가드 활성화 시 아래 주석 해제
  // useEffect(() => {
  //   if (!isInitialized) return;
  //   const onLoginScreen = segments[0] === 'login';
  //   if (!isLoggedIn && !onLoginScreen) {
  //     router.replace('/login');    // 미로그인 → 로그인 화면으로 강제 이동
  //   } else if (isLoggedIn && onLoginScreen) {
  //     router.replace('/analyses'); // 이미 로그인 상태 → 분석 목록으로 이동
  //   }
  // }, [isLoggedIn, isInitialized]);

  // ⚠️ 개발 편의용 주석 — 인증 가드 활성화 시 아래 주석 해제
  // if (!isInitialized) return null;

  return (
    // 전체 화면을 세로로 분할: 상단 Stack(화면 영역) + 하단 BottomNavBar(고정)
    <View style={styles.container}>
      {/* Stack이 남은 공간을 모두 차지하도록 flex: 1 View로 감쌈
          (Stack 컴포넌트 자체는 style prop을 지원하지 않음) */}
      <View style={styles.stack}>
        <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: '#0A0F1E' } }}>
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
      {/* 루트 레이아웃에 배치해 모든 화면에서 탭바가 항상 표시되도록 함 */}
      <BottomNavBar />
    </View>
  );
}
