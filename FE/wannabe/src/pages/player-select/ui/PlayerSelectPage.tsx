import { useState } from 'react';
import { Text, TouchableOpacity, View } from 'react-native';
import { useRouter, type Href } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { usePlayerSelect } from '@/features/create-analysis/hooks/usePlayerSelect';
import { useAnalysisRequestStore } from '@/features/create-analysis/model/useAnalysisRequestStore';
import { useVideoFrameExtractor } from '@/features/create-analysis/hooks/useVideoFrameExtractor';
import { usePlayerDetector } from '@/features/create-analysis/hooks/usePlayerDetector';
import OverlayHeader from '@/shared/ui/header/OverlayHeader';
import PlayerCardList from '@/widgets/player-card-list/ui/PlayerCardList';
import { PlayerItem } from '@/widgets/player-card-list/model/types';
import { styles } from './PlayerSelectPage.styles';

// TODO: 이후 작업에서 YOLO 감지 결과로 교체
const MOCK_PLAYERS: PlayerItem[] = [
  { id: '1', label: 'Person 1', imageSource: { uri: '' } },
  { id: '2', label: 'Person 2', imageSource: { uri: '' } },
];

export default function PlayerSelectPage() {
  const [selectedId, setSelectedId] = useState<string>(MOCK_PLAYERS[0]?.id ?? '');
  const insets = useSafeAreaInsets();
  const router = useRouter();

  // 1. 업로드된 영상에서 균등 프레임 추출
  const videoUri = useAnalysisRequestStore((s) => s.video?.uri);
  const { frames } = useVideoFrameExtractor(videoUri);

  // 2. YOLO 스코어링 → 최고 프레임 선택
  // TODO: 이후 작업에서 감지 결과를 카드 목록에 반영
  usePlayerDetector(frames);

  const { savePlayer } = usePlayerSelect({ selectedId, playerList: MOCK_PLAYERS });

  const onPressNext = () => {
    savePlayer();
    router.push('/wannabe-select' as Href);
  };

  return (
    <View style={styles.container}>
      <View style={styles.content}>
        <Text style={styles.subtitle}>플레이어를 선택해주세요.</Text>
        <PlayerCardList data={MOCK_PLAYERS} selectedId={selectedId} onSelectId={setSelectedId} />
      </View>

      <View style={[styles.footer, { paddingBottom: insets.bottom + 20 }]}>
        <TouchableOpacity style={styles.nextButton} activeOpacity={0.8} onPress={onPressNext}>
          <Text style={styles.nextButtonText}>다음</Text>
        </TouchableOpacity>
      </View>

      <OverlayHeader title="플레이어 선택" />
    </View>
  );
}
