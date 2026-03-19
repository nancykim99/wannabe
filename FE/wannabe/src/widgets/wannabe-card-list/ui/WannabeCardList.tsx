import { useRef } from 'react';
import { FlatList, Image, ImageSourcePropType, View, ViewToken } from 'react-native';

import SelectableCard from '@/shared/ui/selectable-card/SelectableCard';
import { CARD_HEIGHT, CARD_SPACING, CARD_WIDTH, styles } from './WannabeCardList.styles';

export type WannabeItem = {
  id: string;
  label: string;
  imageSource: ImageSourcePropType;
};

type Props = {
  data: WannabeItem[];
  selectedId: string;
  onSelectId: (id: string) => void;
};

export default function WannabeCardList({ data, selectedId, onSelectId }: Props) {
  const onViewableItemsChanged = useRef(({ viewableItems }: { viewableItems: ViewToken[] }) => {
    if (viewableItems.length > 0) {
      onSelectId((viewableItems[0].item as WannabeItem).id);
    }
  }).current;

  const viewabilityConfig = useRef({ itemVisiblePercentThreshold: 60 }).current;

  return (
    <FlatList
      data={data}
      horizontal
      keyExtractor={(item) => item.id}
      showsHorizontalScrollIndicator={false}
      style={styles.list}
      contentContainerStyle={styles.listContent}
      snapToInterval={CARD_WIDTH + CARD_SPACING}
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
          <Image source={item.imageSource} style={styles.cardImage} resizeMode="cover" />
          {selectedId !== item.id && <View style={styles.cardDimOverlay} />}
        </SelectableCard>
      )}
    />
  );
}
