import { useAnalysisRequestStore } from '@/features/create-analysis/model/useAnalysisRequestStore';
import { PlayerItem } from '@/widgets/player-card-list/model/types';

type Params = {
  selectedId: string;
  playerList: PlayerItem[];
};

// 선택된 플레이어 정보를 분석 요청 스토어에 저장
// TODO: 이후 작업에서 bbox, frameTimeMs 함께 저장
export function usePlayerSelect({ selectedId, playerList }: Params) {
  const { setPlayer } = useAnalysisRequestStore();

  const savePlayer = () => {
    const selected = playerList.find((item) => item.id === selectedId);
    if (!selected) return;

    setPlayer({ playerId: selected.id, playerLabel: selected.label });
  };

  return { savePlayer };
}
