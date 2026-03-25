import { useEffect, useState } from 'react';
import { useAuthStore } from '@/shared/store/authStore';
import { fetchWannabeList } from '@/entities/wannabe/api/wannabe';
import type { WannabeDto } from '@/entities/wannabe/types/wannabe';
import type { WannabeItem } from '@/widgets/wannabe-card-list/model/types';

function toWannabeItem(dto: WannabeDto): WannabeItem {
  return {
    id: dto.wannabe_id,
    label: dto.name,
    imageSource: { uri: dto.profile_image_url },
  };
}

type UseWannabeListResult = {
  wannabeList: WannabeItem[];
  isLoading: boolean;
  error: Error | null;
};

export function useWannabeList(): UseWannabeListResult {
  const userId = useAuthStore((s) => s.userId);
  const [wannabeList, setWannabeList] = useState<WannabeItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    if (!userId) return;

    let cancelled = false;

    const load = async () => {
      console.log('[WANNABE] userId:', userId);
      setIsLoading(true);
      try {
        const data = await fetchWannabeList(userId);
        console.log('[WANNABE] 응답:', JSON.stringify(data, null, 2));
        if (!cancelled) {
          setWannabeList(data.map(toWannabeItem));
        }
      } catch (err) {
        console.log('[WANNABE] 에러:', err);
        if (!cancelled) {
          setError(err instanceof Error ? err : new Error('워너비 목록을 불러오지 못했습니다.'));
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    };

    void load();
    return () => {
      cancelled = true;
    };
  }, [userId]);

  return { wannabeList, isLoading, error };
}
