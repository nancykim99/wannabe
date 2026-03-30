import AsyncStorage from '@react-native-async-storage/async-storage';
import { GoogleSignin, statusCodes } from '@react-native-google-signin/google-signin';
import { useEffect } from 'react';
import { loginWithGoogle } from '@/entities/auth/api/auth';
import { useAuthStore } from '@/shared/store/authStore';

export function useGoogleLogin(onSuccess?: () => void) {
  const setAuth = useAuthStore((state) => state.setAuth);

  useEffect(() => {
    const webClientId = process.env.EXPO_PUBLIC_GOOGLE_WEB_CLIENT_ID;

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

      if (!idToken) {
        return;
      }

      const { userId, accessToken, refreshToken } = await loginWithGoogle(idToken);

      await Promise.all([
        AsyncStorage.setItem('userId', userId),
        AsyncStorage.setItem('accessToken', accessToken),
        AsyncStorage.setItem('refreshToken', refreshToken),
      ]);

      setAuth({ userId, accessToken });
      onSuccess?.();
    } catch (error: unknown) {
      const err = error as {
        code?: string;
        message?: string;
        response?: { status?: number; data?: unknown };
      };

      if (err.code === statusCodes.SIGN_IN_CANCELLED) {
        return;
      }

      if (err.code === statusCodes.IN_PROGRESS) {
        console.log('Google sign-in is already in progress.');
        return;
      }

      if (err.code === statusCodes.PLAY_SERVICES_NOT_AVAILABLE) {
        console.error('Google Play Services is not available.');
        return;
      }

      console.error('Google login failed:', err?.code, err?.message, err?.response?.status);
      if (err?.response?.data) {
        console.error('Google login response:', JSON.stringify(err.response.data));
      }
    }
  };

  return { promptAsync, request: null };
}
