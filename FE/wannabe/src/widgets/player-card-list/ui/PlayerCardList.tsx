import { useRef } from 'react';
import { FlatList, View, ViewToken } from 'react-native';
import { Image } from 'expo-image';

import { PlayerItem } from '../model/types';
import SelectableCard from '@/shared/ui/selectable-card/SelectableCard';
import { CARD_HEIGHT, CARD_SPACING, CARD_WIDTH, styles } from './PlayerCardList.styles';

type Props = {
  data: PlayerItem[];
  selectedId: string;
  onSelectId: (id: string) => void;
};

// YOLO로 인식된 플레이어 목록을 가로 스크롤 카드로 표시하는 위젯
// 스크롤 시 화면에 60% 이상 보이는 카드를 자동 선택
export default function PlayerCardList({ data, selectedId, onSelectId }: Props) {
  // 화면에 보이는 아이템이 바뀔 때 자동으로 선택 상태 업데이트
  const onViewableItemsChanged = useRef(({ viewableItems }: { viewableItems: ViewToken[] }) => {
    if (viewableItems.length > 0) {
      onSelectId((viewableItems[0].item as PlayerItem).id);
    }
  }).current;

  // 아이템이 60% 이상 보일 때 viewable로 판단
  const viewabilityConfig = useRef({ itemVisiblePercentThreshold: 60 }).current;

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
      onViewableItemsChanged={onViewableItemsChanged}
      viewabilityConfig={viewabilityConfig}
      renderItem={({ item }) => (
        <SelectableCard
          width={CARD_WIDTH}
          height={CARD_HEIGHT}
          selected={selectedId === item.id}
          style={styles.cardMargin}
        >
          <Image source={item.imageSource} style={styles.cardImage} contentFit="cover" />
          {/* 선택되지 않은 카드에 어두운 오버레이 적용 */}
          {selectedId !== item.id && <View style={styles.cardDimOverlay} />}
        </SelectableCard>
      )}
    />
  );
}
