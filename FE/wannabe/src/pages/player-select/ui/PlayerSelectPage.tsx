import { useState, useEffect } from 'react';
import { ActivityIndicator, Text, TouchableOpacity, View } from 'react-native';
import { useRouter, type Href } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { usePlayerSelect } from '@/features/create-analysis/hooks/usePlayerSelect';
import { useAnalysisRequestStore } from '@/features/create-analysis/model/useAnalysisRequestStore';
import { useVideoFrameExtractor } from '@/features/create-analysis/hooks/useVideoFrameExtractor';
import { usePlayerDetector } from '@/features/create-analysis/hooks/usePlayerDetector';
import { cropPersonImage } from '@/features/create-analysis/lib/yoloUtils';
import OverlayHeader from '@/shared/ui/header/OverlayHeader';
import PlayerCardList from '@/widgets/player-card-list/ui/PlayerCardList';
import { PlayerItem } from '@/widgets/player-card-list/model/types';
import { styles } from './PlayerSelectPage.styles';

export default function PlayerSelectPage() {
  const [selectedId, setSelectedId] = useState<string>('');
  const [playerItems, setPlayerItems] = useState<PlayerItem[]>([]);
  const [isCropping, setIsCropping] = useState(false);
  const insets = useSafeAreaInsets();
  const router = useRouter();

  // 1. 업로드된 영상에서 균등 프레임 추출
  const videoUri = useAnalysisRequestStore((s) => s.video?.uri);
  const { frames, isLoading: isExtractingFrames } = useVideoFrameExtractor(videoUri);

  // 2. YOLO 스코어링 → 최고 프레임 선택
  const { frameScores, isDetecting } = usePlayerDetector(frames);

  // 3. best frame의 감지 결과를 크롭해 PlayerItem[] 생성
  //    각 카드에 bbox(픽셀 좌표)와 frameTimeMs를 함께 저장해
  //    사용자가 선택한 카드의 데이터를 전역으로 넘길 수 있게 한다
  useEffect(() => {
    const bestFrame = frameScores.find((f) => f.isBest);
    if (!bestFrame || bestFrame.detections.length === 0) return;

    let cancelled = false;

    setIsCropping(true);
    const buildCards = async () => {
      // 면적 내림차순 정렬 후 상위 4개 (복식 기준)
      const topDets = [...bestFrame.detections]
        .sort((a, b) => (b.x2 - b.x1) * (b.y2 - b.y1) - (a.x2 - a.x1) * (a.y2 - a.y1))
        .slice(0, 4);

      const items: PlayerItem[] = await Promise.all(
        topDets.map(async (det, idx) => {
          const croppedUri = await cropPersonImage(
            bestFrame.uri,
            det,
            bestFrame.frameWidth,
            bestFrame.frameHeight,
          );
          return {
            id: String(idx + 1),
            label: `Player ${idx + 1}`,
            imageSource: { uri: croppedUri },
            // normalized [0,1] → 원본 프레임 픽셀 좌표로 변환
            bbox: {
              x: Math.round(det.x1 * bestFrame.frameWidth),
              y: Math.round(det.y1 * bestFrame.frameHeight),
              width: Math.round((det.x2 - det.x1) * bestFrame.frameWidth),
              height: Math.round((det.y2 - det.y1) * bestFrame.frameHeight),
            },
            frameTimeMs: bestFrame.timeMs,
          };
        }),
      );

      if (!cancelled) {
        setPlayerItems(items);
        setSelectedId(items[0]?.id ?? '');
        setIsCropping(false);
      }
    };

    buildCards();
    return () => {
      cancelled = true;
    };
  }, [frameScores]);

  const { savePlayer } = usePlayerSelect({ selectedId, playerList: playerItems });

  const onPressNext = () => {
    savePlayer();
    router.push('/wannabe-select' as Href);
  };

  return (
    <View style={styles.container}>
      <View style={styles.content}>
        {!isExtractingFrames && !isDetecting && !isCropping && frameScores.length > 0 && (
          <Text style={styles.subtitle}>플레이어를 선택해주세요.</Text>
        )}
        {isExtractingFrames || isDetecting || isCropping || frameScores.length === 0 ? (
          <ActivityIndicator size="large" color="#E6FF3F" style={{ marginTop: 40 }} />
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

      <OverlayHeader title="플레이어 선택" />
    </View>
  );
}
