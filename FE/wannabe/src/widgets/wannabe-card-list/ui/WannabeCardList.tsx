import { FlatList, Image, NativeScrollEvent, NativeSyntheticEvent, View } from 'react-native';

import { WannabeItem } from '../model/types';
import SelectableCard from '@/shared/ui/selectable-card/SelectableCard';
import { CARD_HEIGHT, CARD_SPACING, CARD_WIDTH, styles } from './WannabeCardList.styles';

type Props = {
  data: WannabeItem[];
  selectedId: string;
  onSelectId: (id: string) => void;
};

export default function WannabeCardList({ data, selectedId, onSelectId }: Props) {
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
      snapToInterval={CARD_WIDTH + CARD_SPACING}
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
          {selectedId !== item.id && <View style={styles.cardDimOverlay} />}
        </SelectableCard>
      )}
    />
  );
}
