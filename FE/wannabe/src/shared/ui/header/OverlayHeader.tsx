import { Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { styles } from '@/shared/ui/header/OverlayHeader.styles';

type Props = {
  title: string;
  subtitle?: string;
  overlay?: boolean;
  children?: React.ReactNode;
};

export default function OverlayHeader({ title, subtitle, overlay = false, children }: Props) {
  const insets = useSafeAreaInsets();

  return (
    <View
      style={[
        styles.container,
        { paddingTop: insets.top + 12 },
        overlay ? styles.overlayContainer : undefined,
      ]}
      pointerEvents={overlay ? 'box-none' : 'auto'}
    >
      <Text style={styles.title}>{title}</Text>
      {subtitle !== undefined && <Text style={styles.subtitle}>{subtitle}</Text>}
      {children}
    </View>
  );
}
