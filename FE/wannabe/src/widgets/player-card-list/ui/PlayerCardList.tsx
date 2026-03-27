import { FlatList, Image, NativeScrollEvent, NativeSyntheticEvent, View } from 'react-native';

import { PlayerItem } from '../model/types';
import SelectableCard from '@/shared/ui/selectable-card/SelectableCard';
import { CARD_HEIGHT, CARD_SPACING, CARD_WIDTH, styles } from './PlayerCardList.styles';

type Props = {
  data: PlayerItem[];
  selectedId: string;
  onSelectId: (id: string) => void;
};

// YOLO로 인식된 플레이어 목록을 가로 스크롤 카드로 표시하는 위젯
// 스크롤이 멈춘 후 중앙에 위치한 카드를 자동 선택
export default function PlayerCardList({ data, selectedId, onSelectId }: Props) {
  // 스크롤 중 화면 중앙에 가장 가까운 카드를 실시간으로 선택
  const onScroll = (event: NativeSyntheticEvent<NativeScrollEvent>) => {
    const offsetX = event.nativeEvent.contentOffset.x;
    const index = Math.round(offsetX / (CARD_WIDTH + CARD_SPACING));
    const clampedIndex = Math.max(0, Math.min(index, data.length - 1));
    const centeredId = data[clampedIndex].id;
    if (centeredId !== selectedId) {
      onSelectId(centeredId);
    }
  };

  return (
    <FlatList
      data={data}
      horizontal
      keyExtractor={(item) => item.id}
      showsHorizontalScrollIndicator={false}
      style={styles.list}
      contentContainerStyle={styles.listContent}
      snapToInterval={CARD_WIDTH + CARD_SPACING} // 카드 단위로 스냅 스크롤
      decelerationRate="fast"
      onScroll={onScroll}
      scrollEventThrottle={16}
      renderItem={({ item }) => (
        <SelectableCard
          width={CARD_WIDTH}
          height={CARD_HEIGHT}
          selected={selectedId === item.id}
          style={styles.cardMargin}
        >
          <Image source={item.imageSource} style={styles.cardImage} resizeMode="cover" />
          {/* 선택되지 않은 카드에 어두운 오버레이 적용 */}
          {selectedId !== item.id && <View style={styles.cardDimOverlay} />}
        </SelectableCard>
      )}
    />
  );
}
