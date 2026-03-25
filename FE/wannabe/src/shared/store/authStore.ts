import { create } from 'zustand';
import AsyncStorage from '@react-native-async-storage/async-storage';

type AuthState = {
  accessToken: string | null;
  userId: string | null;
  isLoggedIn: boolean;
  isInitialized: boolean;
  setAuth: (auth: { userId: string; accessToken: string }) => void;
  logout: () => Promise<void>;
  initAuth: () => Promise<void>;
};

// ⚠️ 테스트용 mock — 로그인 없이 테스트할 때 아래 주석 해제 후 사용
// const TEST_USER_ID = 'aaaaaaaa-0000-0000-0000-000000000001';
// const TEST_USER_ID = '9d21a94d-0db3-46da-82fc-a9321e3b9c03';

export const useAuthStore = create<AuthState>((set) => ({
  // ── mock 초기값 (테스트 시 아래 4줄 주석 해제, 실제 초기값 4줄 주석 처리) ──
  // accessToken: 'mock-access-token',
  // userId: TEST_USER_ID,
  // isLoggedIn: true,
  // isInitialized: true,

  // ── 실제 초기값 ──
  accessToken: null,
  userId: null,
  isLoggedIn: false,
  isInitialized: false,

  // 로그인 성공 후 호출 — 상태 업데이트
  setAuth: ({ userId, accessToken }) => {
    set({ userId, accessToken, isLoggedIn: true, isInitialized: true });
  },

  // 로그아웃 — AsyncStorage + 상태 초기화
  logout: async () => {
    await AsyncStorage.multiRemove(['userId', 'accessToken', 'refreshToken']);
    set({ userId: null, accessToken: null, isLoggedIn: false });
  },

  // 앱 시작 시 호출 — AsyncStorage에서 로그인 상태 복원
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
