import { useState, useEffect } from 'react';
import { Text, TouchableOpacity, View } from 'react-native';
import { useRouter, type Href } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { usePlayerSelect } from '@/features/create-analysis/hooks/usePlayerSelect';
import { useAnalysisRequestStore } from '@/features/create-analysis/model/useAnalysisRequestStore';
import { TennisBallSpinner } from '@/shared/ui/loading-spinner';
import OverlayHeader from '@/shared/ui/header/OverlayHeader';
import PlayerCardList from '@/widgets/player-card-list/ui/PlayerCardList';
import { usePlayerCards } from '../hooks/usePlayerCards';
import { styles } from './PlayerSelectPage.styles';

export default function PlayerSelectPage() {
  const [selectedId, setSelectedId] = useState<string>('');
  const insets = useSafeAreaInsets();
  const router = useRouter();

  const videoUri = useAnalysisRequestStore((s) => s.video?.uri);
  const { playerItems, isLoading } = usePlayerCards(videoUri);

  useEffect(() => {
    if (playerItems.length > 0) {
      setSelectedId(playerItems[0].id);
    }
  }, [playerItems]);

  const { savePlayer } = usePlayerSelect({ selectedId, playerList: playerItems });

  const onPressNext = () => {
    savePlayer();
    router.push('/wannabe-select' as Href);
  };

  return (
    <View style={styles.container}>
      <OverlayHeader title="플레이어 선택" />

      <View style={styles.content}>
        {!isLoading && playerItems.length > 0 && (
          <Text style={styles.subtitle}>플레이어를 선택해주세요.</Text>
        )}
        {isLoading ? (
          <TennisBallSpinner message="AI가 플레이어를 인식중" />
        ) : playerItems.length === 0 ? (
          <Text style={{ color: '#fff', textAlign: 'center', marginTop: 40 }}>
            감지된 플레이어가 없습니다.
          </Text>
        ) : (
          <PlayerCardList data={playerItems} selectedId={selectedId} onSelectId={setSelectedId} />
        )}
      </View>

      <View style={[styles.footer, { paddingBottom: insets.bottom + 20 }]}>
        <TouchableOpacity
          style={[styles.nextButton, playerItems.length === 0 && { opacity: 0.4 }]}
          activeOpacity={0.8}
          onPress={onPressNext}
          disabled={playerItems.length === 0}
        >
          <Text style={styles.nextButtonText}>다음</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}
