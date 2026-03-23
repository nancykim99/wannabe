import { useState } from 'react';
import { Text, TouchableOpacity, View } from 'react-native';
import { useRouter, type Href } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { usePlayerSelect } from '@/features/create-analysis/hooks/usePlayerSelect';
import { useAnalysisRequestStore } from '@/features/create-analysis/model/useAnalysisRequestStore';
import { useVideoFrameExtractor } from '@/features/create-analysis/hooks/useVideoFrameExtractor';
import OverlayHeader from '@/shared/ui/header/OverlayHeader';
import PlayerCardList from '@/widgets/player-card-list/ui/PlayerCardList';
import { PlayerItem } from '@/widgets/player-card-list/model/types';
import { styles } from './PlayerSelectPage.styles';

// TODO: YOLO 추론 결과로 교체
// 플레이어 선택 페이지 진입 시 frameExtractor → detector → cropper 순으로 실행되어
// 실제 DetectedObject[] 데이터로 대체될 예정
const MOCK_PLAYERS: PlayerItem[] = [
  {
    id: '1',
    label: 'Person 1',
    imageSource: { uri: '' }, // TODO: YOLO 크롭 이미지 URI로 교체
  },
  {
    id: '2',
    label: 'Person 2',
    imageSource: { uri: '' }, // TODO: YOLO 크롭 이미지 URI로 교체
  },
];

export default function PlayerSelectPage() {
  // 현재 선택된 플레이어 id. 초기값은 첫 번째 카드
  const [selectedId, setSelectedId] = useState<string>(MOCK_PLAYERS[0]?.id ?? '');
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const { savePlayer } = usePlayerSelect({ selectedId, playerList: MOCK_PLAYERS });

  // 업로드 페이지에서 저장한 비디오 URI를 가져와 프레임 추출
  const videoUri = useAnalysisRequestStore((s) => s.video?.uri);
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  const { frames: _frames } = useVideoFrameExtractor(videoUri);

  // TODO: _frames 준비되면 YOLO 객체 인식 → 크롭 이미지 생성 → MOCK_PLAYERS 대체

  const onPressNext = () => {
    savePlayer();
    router.push('/wannabe-select' as Href);
  };

  return (
    <View style={styles.container}>
      <View style={styles.content}>
        <Text style={styles.subtitle}>플레이어를 선택해주세요.</Text>
        {/* YOLO로 인식된 플레이어 목록을 카드 형식으로 표시 */}
        <PlayerCardList data={MOCK_PLAYERS} selectedId={selectedId} onSelectId={setSelectedId} />
      </View>

      <View style={[styles.footer, { paddingBottom: insets.bottom + 20 }]}>
        {/* onPress: 선택한 플레이어 정보를 다음 페이지로 전달 */}
        <TouchableOpacity style={styles.nextButton} activeOpacity={0.8} onPress={onPressNext}>
          <Text style={styles.nextButtonText}>다음</Text>
        </TouchableOpacity>
      </View>

      <OverlayHeader title="플레이어 선택" />
    </View>
  );
}
