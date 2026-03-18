import { View } from 'react-native';
import { styles } from '@/widgets/analysis-video/ui/AnalysisVideoSection.styles';

type Props = {
  isPlaying: boolean;
};

export default function PlaybackIndicator({ isPlaying }: Props) {
  if (isPlaying) {
    return (
      <View style={styles.pauseIcon}>
        <View style={styles.pauseBar} />
        <View style={styles.pauseBar} />
      </View>
    );
  }

  return <View style={styles.playIcon} />;
}
