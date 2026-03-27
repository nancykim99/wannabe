import { useRef } from 'react';
import {
  Animated,
  FlatList,
  Image,
  NativeScrollEvent,
  NativeSyntheticEvent,
  View,
} from 'react-native';

import { WannabeItem } from '../model/types';
import SelectableCard from '@/shared/ui/selectable-card/SelectableCard';
import { CARD_HEIGHT, CARD_SPACING, CARD_WIDTH, styles } from './WannabeCardList.styles';

type Props = {
  data: WannabeItem[];
  selectedId: string;
  onSelectId: (id: string) => void;
};

type CardItemProps = {
  item: WannabeItem;
  index: number;
  scrollX: Animated.Value;
  selectedId: string;
};

function CardItem({ item, index, scrollX, selectedId }: CardItemProps) {
  const scale = scrollX.interpolate({
    inputRange: [
      (index - 1) * (CARD_WIDTH + CARD_SPACING),
      index * (CARD_WIDTH + CARD_SPACING),
      (index + 1) * (CARD_WIDTH + CARD_SPACING),
    ],
    outputRange: [0.9, 1, 0.9],
    extrapolate: 'clamp',
  });

  const isSelected = selectedId === item.id;

  return (
    <Animated.View
      style={[
        styles.cardMargin,
        { transform: [{ scale }], zIndex: isSelected ? 10 : 1, elevation: isSelected ? 10 : 1 },
      ]}
    >
      <SelectableCard width={CARD_WIDTH} height={CARD_HEIGHT} selected={isSelected}>
        <Image source={item.imageSource} style={styles.cardImage} resizeMode="cover" />
        {!isSelected && <View style={styles.cardDimOverlay} />}
      </SelectableCard>
    </Animated.View>
  );
}

export default function WannabeCardList({ data, selectedId, onSelectId }: Props) {
  const scrollX = useRef(new Animated.Value(0)).current;
  const selectedIdRef = useRef(selectedId);
  selectedIdRef.current = selectedId;

  const onScroll = (event: NativeSyntheticEvent<NativeScrollEvent>) => {
    const offsetX = event.nativeEvent.contentOffset.x;
    scrollX.setValue(offsetX);

    const index = Math.round(offsetX / (CARD_WIDTH + CARD_SPACING));
    const clampedIndex = Math.max(0, Math.min(index, data.length - 1));
    const centeredId = data[clampedIndex].id;
    if (centeredId !== selectedIdRef.current) {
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
      renderItem={({ item, index }) => (
        <CardItem item={item} index={index} scrollX={scrollX} selectedId={selectedId} />
      )}
    />
  );
}
