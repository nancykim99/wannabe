import { useEffect } from 'react';
import * as WebBrowser from 'expo-web-browser';
import * as AuthSession from 'expo-auth-session';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { loginWithGoogle } from '@/entities/auth/api/auth';

// expo-auth-session이 OAuth 완료 후 브라우저를 자동으로 닫아줌
WebBrowser.maybeCompleteAuthSession();

// 구글 OAuth 설정값
const CLIENT_ID = process.env.EXPO_PUBLIC_GOOGLE_CLIENT_ID!;

// expo-auth-session이 자동으로 생성하는 redirect URI
// 형식: https://auth.expo.io/@계정/앱이름
const redirectUri = AuthSession.makeRedirectUri();

const discovery = {
  authorizationEndpoint: 'https://accounts.google.com/o/oauth2/v2/auth',
};

export function useGoogleLogin(onSuccess: () => void) {
  const [request, response, promptAsync] = AuthSession.useAuthRequest(
    {
      clientId: CLIENT_ID,
      redirectUri,
      scopes: ['openid', 'email', 'profile'], // 요청할 구글 계정 정보 범위
      responseType: AuthSession.ResponseType.Code, // code 방식으로 인증
    },
    discovery,
  );

  useEffect(() => {
    if (response?.type !== 'success') return;

    const code = response.params.code; // 구글이 반환한 인증 코드

    const handleLogin = async () => {
      // 백엔드에 code 전달 → accessToken, refreshToken 받기
      const { accessToken, refreshToken } = await loginWithGoogle(code);

      // 토큰을 AsyncStorage에 저장
      await AsyncStorage.setItem('accessToken', accessToken);
      await AsyncStorage.setItem('refreshToken', refreshToken);

      // 로그인 성공 → 화면 이동 (LoginPage에서 전달받은 함수 실행)
      onSuccess();
    };

    void handleLogin();
  }, [response]);

  // promptAsync: 구글 로그인 창을 여는 함수 — GoogleLoginButton에 전달
  return { promptAsync, request };
}
