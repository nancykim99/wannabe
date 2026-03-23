import { ReactNode } from 'react';
import { StyleProp, View, ViewStyle } from 'react-native';

import { styles } from './SelectableCard.styles';

type Props = {
  selected?: boolean;
  width: number;
  height: number;
  style?: StyleProp<ViewStyle>;
  children?: ReactNode;
};

export default function SelectableCard({
  selected = false,
  width,
  height,
  style,
  children,
}: Props) {
  return (
    <View style={[styles.card, { width, height }, selected && styles.cardSelected, style]}>
      {children}
    </View>
  );
}
