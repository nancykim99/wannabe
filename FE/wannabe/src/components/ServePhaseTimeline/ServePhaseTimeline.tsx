import { Pressable, Text, View } from 'react-native';
import { styles } from './ServePhaseTimeline.styles';

// 서브 단계 타입
export type PhaseKey = 'toss' | 'backswing' | 'finish';

// 서브 단계 타임라인 props
type Props = {
  currentPhase: PhaseKey;
  onPressPhase: (phase: PhaseKey) => void;
};

const PHASES: { key: PhaseKey; label: string }[] = [
  { key: 'toss', label: '토스' },
  { key: 'backswing', label: '백스윙' },
  { key: 'finish', label: '피니쉬' },
];

// 서브 단계 타임라인 컴포넌트

export default function ServePhaseTimeline({ currentPhase, onPressPhase }: Props) {
  const selectedIndex = PHASES.findIndex((phase) => phase.key === currentPhase);

  return (
    <View style={styles.container}>
      <View style={styles.timelineWrapper}>
        <View style={styles.segmentRow}>
          {PHASES.map((phase, index) => {
            const isLineActive = index <= selectedIndex;
            const isLabelActive = index === selectedIndex;

            return (
              <Pressable
                key={phase.key}
                style={styles.segmentPressable}
                onPress={() => onPressPhase(phase.key)}
              >
                <View style={styles.segmentTop}>
                  <View style={styles.dot} />
                  <View style={[styles.line, isLineActive && styles.activeLine]} />
                </View>

                <View style={styles.segmentBottom}>
                  <Text style={[styles.labelText, isLabelActive && styles.activeLabelText]}>
                    {phase.label}
                  </Text>
                </View>
              </Pressable>
            );
          })}

          <View style={styles.lastDotWrapper}>
            <View style={styles.dot} />
          </View>
        </View>
      </View>
    </View>
  );
}
