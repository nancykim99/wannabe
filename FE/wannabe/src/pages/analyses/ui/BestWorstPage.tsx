import {
  View,
  Text,
  TouchableOpacity,
  ScrollView,
  ActivityIndicator,
  LayoutAnimation,
  Platform,
  UIManager,
} from 'react-native';
import { useState } from 'react';
import { Ionicons } from '@expo/vector-icons';

if (Platform.OS === 'android') {
  UIManager.setLayoutAnimationEnabledExperimental?.(true);
}
import { SafeAreaView } from 'react-native-safe-area-context';
import { LinearGradient } from 'expo-linear-gradient';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { useBestWorst } from '@/features/analysis-detail/hooks/useBestWorst';
import type { ParsedSubAnalysis } from '@/entities/analysis/types/bestWorst';
import { HeroCard } from './HeroCard';
import { MiniCard } from './MiniCard';
import { styles } from './BestWorstPage.styles';

function SectionLabel({ type }: { type: 'BEST' | 'WORST' }) {
  const color = type === 'BEST' ? '#DFFF00' : '#FF4B4B';
  return (
    <View style={styles.sectionLabel}>
      <View style={[styles.sectionDot, { backgroundColor: color }]} />
      <Text style={[styles.sectionText, { color }]}>{type}</Text>
    </View>
  );
}

function Section({
  type,
  items,
  analysisId,
}: {
  type: 'BEST' | 'WORST';
  items: ParsedSubAnalysis[];
  analysisId: string;
}) {
  const router = useRouter();
  const [heroIndex, setHeroIndex] = useState(0);

  if (items.length === 0) return null;

  const handleMiniPress = (tappedIndex: number, item: ParsedSubAnalysis) => {
    LayoutAnimation.configureNext({
      duration: 600,
      update: { type: LayoutAnimation.Types.easeInEaseOut },
    });
    setHeroIndex(tappedIndex);
    setTimeout(() => {
      router.push(`/analyses/${analysisId}/${item.subAnalysisId}`);
    }, 650);
  };

  return (
    <>
      <SectionLabel type={type} />
      {items.map((item, index) =>
        index === heroIndex ? (
          <HeroCard key={item.subAnalysisId} item={item} analysisId={analysisId} />
        ) : (
          <MiniCard
            key={item.subAnalysisId}
            item={item}
            analysisId={analysisId}
            onPress={() => handleMiniPress(index, item)}
          />
        ),
      )}
    </>
  );
}

export function BestWorstPage() {
  const router = useRouter();
  const { analysisId, wannabeName: wannabeNameParam } = useLocalSearchParams<{
    analysisId: string;
    wannabeName: string;
  }>();
  const { bestItems, worstItems, wannabeName, isLoading, error, refetch } = useBestWorst(
    analysisId ?? '',
    wannabeNameParam ?? '',
  );

  const hasData = bestItems.length > 0 || worstItems.length > 0;

  return (
    <View style={styles.container}>
      <SafeAreaView edges={['top']} style={{ backgroundColor: '#0F1B2A' }}>
        <View style={styles.header}>
          <TouchableOpacity style={styles.backButton} onPress={() => router.back()}>
            <Ionicons name="chevron-back" size={24} color="#ffffff" />
          </TouchableOpacity>
          <Text style={styles.headerTitle}>Best & Worst</Text>
          {wannabeName && <Text style={styles.headerSub}>{wannabeName}</Text>}
        </View>
      </SafeAreaView>

      {isLoading && (
        <View style={styles.centered}>
          <ActivityIndicator color="#DFFF00" size="large" />
        </View>
      )}

      {!isLoading && error && (
        <View style={styles.centered}>
          <Text style={styles.errorText}>불러오지 못했습니다.</Text>
          <TouchableOpacity onPress={refetch}>
            <Text style={styles.retryText}>다시 시도</Text>
          </TouchableOpacity>
        </View>
      )}

      {!isLoading && !error && !hasData && (
        <View style={styles.centered}>
          <Text style={styles.emptyText}>분석 결과가 없습니다.</Text>
        </View>
      )}

      {!isLoading && !error && hasData && (
        <ScrollView
          style={styles.scroll}
          contentContainerStyle={styles.scrollContent}
          showsVerticalScrollIndicator={false}
        >
          <Section type="BEST" items={bestItems} analysisId={analysisId ?? ''} />
          {bestItems.length > 0 && worstItems.length > 0 && <View style={styles.divider} />}
          <Section type="WORST" items={worstItems} analysisId={analysisId ?? ''} />
        </ScrollView>
      )}

      <LinearGradient
        colors={['transparent', '#0a0f0a']}
        style={styles.bottomFade}
        pointerEvents="none"
      />
    </View>
  );
}
