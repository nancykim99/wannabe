import AsyncStorage from '@react-native-async-storage/async-storage';
import { GoogleSignin } from '@react-native-google-signin/google-signin';
import { create } from 'zustand';

type AuthState = {
  accessToken: string | null;
  userId: string | null;
  isLoggedIn: boolean;
  isInitialized: boolean;
  setAuth: (auth: { userId: string; accessToken: string }) => void;
  logout: () => Promise<void>;
  initAuth: () => Promise<void>;
};

export const useAuthStore = create<AuthState>((set) => ({
  accessToken: null,
  userId: null,
  isLoggedIn: false,
  isInitialized: false,

  setAuth: ({ userId, accessToken }) => {
    set({ userId, accessToken, isLoggedIn: true, isInitialized: true });
  },

  logout: async () => {
    try {
      await GoogleSignin.revokeAccess();
      await GoogleSignin.signOut();
    } catch {
      // Ignore Google session cleanup failures and still clear local auth state.
    }

    await AsyncStorage.multiRemove(['userId', 'accessToken', 'refreshToken', 'displayName']);
    set({ userId: null, accessToken: null, isLoggedIn: false, isInitialized: true });
  },

  initAuth: async () => {
    const [userId, accessToken] = await Promise.all([
      AsyncStorage.getItem('userId'),
      AsyncStorage.getItem('accessToken'),
    ]);

    set({
      userId,
      accessToken,
      isLoggedIn: !!(userId && accessToken),
      isInitialized: true,
    });
  },
}));
