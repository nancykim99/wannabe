import { useEffect, useState } from 'react';
import { useAuthStore } from '@/shared/store/authStore';
import { fetchWannabeList } from '@/entities/wannabe/api/wannabe';
import type { WannabeDto } from '@/entities/wannabe/types/wannabe';
import type { WannabeItem } from '@/widgets/wannabe-card-list/model/types';
import { getWannabeAsset } from '@/shared/lib/wannabeAssets';

function toWannabeItem(dto: WannabeDto): WannabeItem {
  const asset = getWannabeAsset(dto.wannabe_id);
  const imageSource = asset?.profile_image ??
    asset?.profile_image_mini ?? { uri: dto.profile_image_url ?? undefined };
  return {
    id: dto.wannabe_id,
    label: dto.name,
    imageSource,
  };
}

type UseWannabeListResult = {
  wannabeList: WannabeItem[];
  isLoading: boolean;
  error: Error | null;
};

export function useWannabeList(): UseWannabeListResult {
  // [설명]: API 호출 시 X-User-Id 헤더 값으로 사용하기 위해 userId를 zustand에서 가져옵니다.
  const isLoggedIn = useAuthStore((s) => s.isLoggedIn);
  const userId = useAuthStore((s) => s.userId);
  const [wannabeList, setWannabeList] = useState<WannabeItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    // [설명]: 로그인하지 않았거나 안전하게 userId를 가져오지 못한 상태라면 서버 요청을 무시합니다.
    if (!isLoggedIn || !userId) return;

    let cancelled = false;

    const load = async () => {
      // TODO: 배포 전 삭제
      console.log('[WANNABE] 목록 로딩 시작');
      setIsLoading(true);
      try {
        // 백엔드의 X-User-Id 헤더에 전달될 수 있도록 userId 파라미터를 인자로 넘긴다.
        const data = await fetchWannabeList(userId);
        // TODO: 배포 전 삭제
        console.log('[WANNABE] 응답:', JSON.stringify(data, null, 2));
        if (!cancelled) {
          setWannabeList(data.map(toWannabeItem));
        }
      } catch (err) {
        // [설명]: ESLint 의 Unexpected any 에러를 우회하거나 해결하기 위해 명시적 타입(any)을 쓰지 않고 내부에서 객체 형태로 단언(as)하여 사용합니다.
        const error = err as { response?: { data?: unknown }; message?: string };

        // TODO: 배포 전 삭제
        console.log('[WANNABE] 에러:', err);
        console.log('[WANNABE] 상세 에러 메세지:', error.response?.data || error.message);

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
    // [설명]: Hook(useEffect) 내부에서 userId 변수를 사용하기 때문에 의존성 배열에 반드시 추가해 주어야 ESLint 경고가 사라집니다.
  }, [isLoggedIn, userId]);

  return { wannabeList, isLoading, error };
}
