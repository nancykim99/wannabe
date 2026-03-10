import { Pressable, Text, View } from 'react-native';
import { styles } from './ServePhaseTabs.styles';

export type PhaseKey = 'toss' | 'backswing' | 'finish';

type Props = {
  selectedPhase: PhaseKey;
  onPressPhase: (phase: PhaseKey) => void;
};

const PHASES: { key: PhaseKey; label: string }[] = [
  { key: 'toss', label: '토스' },
  { key: 'backswing', label: '백스윙' },
  { key: 'finish', label: '피니쉬' },
];

export default function ServePhaseTabs({ selectedPhase, onPressPhase }: Props) {
  return (
    <View style={styles.container}>
      {PHASES.map((phase) => {
        const isSelected = selectedPhase === phase.key;

        return (
          <Pressable
            key={phase.key}
            style={[styles.button, isSelected && styles.selectedButton]}
            onPress={() => onPressPhase(phase.key)}
          >
            <Text style={[styles.buttonText, isSelected && styles.selectedButtonText]}>
              {phase.label}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}
