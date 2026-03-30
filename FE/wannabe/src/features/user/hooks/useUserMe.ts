import { useEffect, useState } from 'react';
import { fetchUserMe } from '@/entities/user/api/user';
import { useAuthStore } from '@/shared/store/authStore';

type UseUserMeResult = {
  nickname: string | null;
};

export function useUserMe(): UseUserMeResult {
  const userId = useAuthStore((s) => s.userId);
  const [nickname, setNickname] = useState<string | null>(null);

  useEffect(() => {
    if (!userId) {
      setNickname(null);
      return;
    }

    let isMounted = true;

    const loadUserMe = async () => {
      try {
        const user = await fetchUserMe(userId);
        if (!isMounted) return;
        setNickname(user.nickname);
      } catch (error) {
        if (!isMounted) return;
        console.error('useUserMe fetch failed:', error);
        setNickname(null);
      }
    };

    void loadUserMe();

    return () => {
      isMounted = false;
    };
  }, [userId]);

  return { nickname };
}
