import { useEffect, useState } from 'react';
import { useAuthStore } from '@/shared/store/authStore';

type UseUserMeResult = {
  nickname: string | null;
};

export function useUserMe(): UseUserMeResult {
  const userId = useAuthStore((s) => s.userId);
  const [nickname, setNickname] = useState<string | null>(null);

  useEffect(() => {
    if (!userId) return;

    // ⚠️ TODO: mock — API 구현 후 아래 주석 해제하고 mock 제거
    // client
    //   .get<UserMeDto>('/users/me', { headers: { 'X-User-Id': userId } })
    //   .then((res) => { setNickname(res.data.nickname); })
    //   .catch((err) => { console.error('useUserMe fetch failed:', err); });
    setNickname('테스트유저');
  }, [userId]);

  return { nickname };
}
