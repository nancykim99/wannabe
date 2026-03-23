import { useEffect } from 'react';
import { Stack } from 'expo-router';
import { registerUser } from '@/entities/user/api/user';

export default function RootLayout() {
  useEffect(() => {
    const initializeUser = async () => {
      try {
        // 앱 최초 진입 시 UUID를 생성(또는 기존 값 재사용)하고
        // 백엔드에 사용자 등록 요청을 보냄
        const result = await registerUser();

        // ********* 개발 중 등록 결과 확인용 로그 *********
        console.log('사용자 등록 성공:', result);
      } catch (error) {
        // 사용자 등록 실패 시 에러 로그 출력
        console.error('사용자 등록 실패:', error);
      }
    };

    void initializeUser();
  }, []);

  return (
    <Stack screenOptions={{ headerShown: false }}>
      <Stack.Screen name="index" />
      <Stack.Screen name="login/index" />
      <Stack.Screen name="wannabe-select/index" />
      <Stack.Screen name="analyses/[analysisId]/index" />
      <Stack.Screen name="analyses/[analysisId]/[itemId]" />
    </Stack>
  );
}
