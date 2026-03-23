import { useEffect } from 'react';
import { StyleSheet, View } from 'react-native';
import { Stack } from 'expo-router';
import BottomNavBar from '@/shared/ui/bottom-nav/BottomNavBar';

const styles = StyleSheet.create({
  container: { flex: 1 },
  stack: { flex: 1, overflow: 'hidden' },
});

export default function RootLayout() {
  useEffect(() => {
    const initializeUser = async () => {
      try {
        // 앱 최초 진입 시 UUID를 생성(또는 기존 값 재사용)하고
        // 백엔드에 사용자 등록 요청을 보냄
        //const result = await registerUser();
        // ********* 개발 중 등록 결과 확인용 로그 *********
        //console.log('사용자 등록 성공:', result);
      } catch {
        // 사용자 등록 실패 시 에러 로그 출력
        //console.error('사용자 등록 실패:', error);
      }
    };

    void initializeUser();
  }, []);

  return (
    // 전체 화면을 세로로 분할: 상단 Stack(화면 영역) + 하단 BottomNavBar(고정)
    <View style={styles.container}>
      {/* Stack이 남은 공간을 모두 차지하도록 flex: 1 View로 감쌈
          (Stack 컴포넌트 자체는 style prop을 지원하지 않음) */}
      <View style={styles.stack}>
        <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: '#0A0F1E' } }}>
          <Stack.Screen name="index" />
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
