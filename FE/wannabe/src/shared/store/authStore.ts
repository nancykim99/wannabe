import { create } from 'zustand';

// ⚠️ 테스트용 mock — 로그인 담당자 구현으로 교체 필요
// userId는 실제 서버에 등록된 UUID로 변경하세요
const TEST_USER_ID = 'eb3246ac-9747-4216-b5cb-103231611cca';

type AuthState = {
  accessToken: string | null;
  userId: string | null;
  isLoggedIn: boolean;
  isInitialized: boolean;
};

export const useAuthStore = create<AuthState>(() => ({
  accessToken: 'mock-access-token',
  userId: TEST_USER_ID,
  isLoggedIn: true,
  isInitialized: true,
}));
