import { View } from 'react-native';
import { styles } from '@/features/video-play-pause/ui/PlayPauseButton.styles';

type Props = {
  isPlaying: boolean;
};

export default function PlayPauseButton({ isPlaying }: Props) {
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
