import { useEffect } from 'react';
import { GoogleSignin, statusCodes } from '@react-native-google-signin/google-signin';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { loginWithGoogle } from '@/entities/auth/api/auth';
import { useAuthStore } from '@/shared/store/authStore';

export function useGoogleLogin(onSuccess: () => void) {
  const setAuth = useAuthStore((state) => state.setAuth);

  useEffect(() => {
    const webClientId = process.env.EXPO_PUBLIC_GOOGLE_WEB_CLIENT_ID;
    console.log('🔧 webClientId:', webClientId);

    // 컴포넌트 마운트 후 구글 로그인 초기화
    GoogleSignin.configure({
      webClientId: webClientId!,
      offlineAccess: false,
    });
  }, []);

  const promptAsync = async () => {
    try {
      await GoogleSignin.hasPlayServices({ showPlayServicesUpdateDialog: true });

      const userInfo = await GoogleSignin.signIn();
      const idToken = userInfo.data?.idToken;

      console.log('✅ idToken 수신 완료');

      if (!idToken) {
        console.error('❌ idToken 없음');
        return;
      }

      console.log('📡 백엔드 호출 시작');
      const { userId, accessToken, refreshToken } = await loginWithGoogle(idToken);
      console.log('🎉 로그인 성공');

      // AsyncStorage에 세 값 모두 저장 (독립적이므로 병렬 실행)
      await Promise.all([
        AsyncStorage.setItem('userId', userId),
        AsyncStorage.setItem('accessToken', accessToken),
        AsyncStorage.setItem('refreshToken', refreshToken),
      ]);

      // 앱 상태(authStore)도 즉시 업데이트
      setAuth({ userId, accessToken });

      onSuccess();
    } catch (error: unknown) {
      const err = error as {
        code?: string;
        message?: string;
        response?: { status?: number; data?: unknown };
      };
      if (err.code === statusCodes.SIGN_IN_CANCELLED) {
        console.log('🚫 로그인 취소');
      } else if (err.code === statusCodes.IN_PROGRESS) {
        console.log('⏳ 로그인 진행 중');
      } else if (err.code === statusCodes.PLAY_SERVICES_NOT_AVAILABLE) {
        console.error('❌ Google Play Services 없음');
      } else {
        console.error('❌ 에러 코드:', err?.code);
        console.error('❌ 에러 메시지:', err?.message);
        console.error('❌ 응답 상태:', err?.response?.status);
        console.error('❌ 응답 데이터:', JSON.stringify(err?.response?.data));
      }
    }
  };

  return { promptAsync, request: null };
}
