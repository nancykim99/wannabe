import { Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { styles } from '@/components/common/header/OverlayHeader.styles';

type Props = {
  title: string;
};

export default function OverlayHeader({ title }: Props) {
  const insets = useSafeAreaInsets();

  return (
    <View
      style={[
        styles.container,
        {
          paddingTop: insets.top + 12,
        },
      ]}
      pointerEvents="box-none"
    >
      <View style={styles.titleBlock} pointerEvents="auto">
        <Text style={styles.title}>{title}</Text>
      </View>
    </View>
  );
}
