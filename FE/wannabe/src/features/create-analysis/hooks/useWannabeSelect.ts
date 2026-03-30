import { useAnalysisRequestStore } from '@/features/create-analysis/model/useAnalysisRequestStore';
import { WannabeItem } from '@/widgets/wannabe-card-list/model/types';

type Params = {
  selectedId: string;
  wannabeList: WannabeItem[];
};

// 선택된 워너비 정보를 분석 요청 스토어에 저장
export function useWannabeSelect({ selectedId, wannabeList }: Params) {
  const { setWannabe } = useAnalysisRequestStore();

  const saveWannabe = () => {
    const selected = wannabeList.find((item) => item.id === selectedId);
    if (!selected) return;

    setWannabe({ wannabeId: selected.id, wannabeLabel: selected.label });
  };

  return { saveWannabe };
}
