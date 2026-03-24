import { StyleSheet, View } from 'react-native';
import { Stack } from 'expo-router';
import BottomNavBar from '@/shared/ui/bottom-nav/BottomNavBar';

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0A0F1E' },
  stack: { flex: 1, overflow: 'hidden' },
});

const styles = StyleSheet.create({
  container: { flex: 1 },
  stack: { flex: 1 },
});

export default function RootLayout() {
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
