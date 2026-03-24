import { create } from 'zustand';

// ⚠️ 테스트용 mock — 로그인 담당자 구현으로 교체 필요
// userId는 실제 서버에 등록된 UUID로 변경하세요

// total_analyses 없는 user id: 9d21a94d-0db3-46da-82fc-a9321e3b9c03
const TEST_USER_ID = 'aaaaaaaa-0000-0000-0000-000000000001';
// const TEST_USER_ID = '9d21a94d-0db3-46da-82fc-a9321e3b9c03';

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
