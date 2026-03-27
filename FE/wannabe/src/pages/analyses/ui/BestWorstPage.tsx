import { useLocalSearchParams } from 'expo-router';
import { ActivityIndicator, ScrollView, Text, TouchableOpacity, View } from 'react-native';
import { useBestWorst } from '@/features/analysis-detail/hooks/useBestWorst';
import OverlayHeader from '@/shared/ui/header/OverlayHeader';
import { HeroCard } from '@/widgets/analyses-list/HeroCard';
import { MiniCard } from '@/widgets/analyses-list/MiniCard';
import { styles } from './BestWorstPage.styles';

export function BestWorstPage() {
  const { analysisId, wannabeName } = useLocalSearchParams<{
    analysisId?: string;
    wannabeName?: string;
  }>();

  const resolvedAnalysisId = Array.isArray(analysisId) ? analysisId[0] : analysisId;
  const resolvedWannabeName = Array.isArray(wannabeName) ? wannabeName[0] : wannabeName;

  const {
    bestItems,
    worstItems,
    wannabeName: matchedWannabeName,
    isLoading,
    error,
    refetch,
  } = useBestWorst(resolvedAnalysisId ?? '', resolvedWannabeName ?? '워너비');

  if (!resolvedAnalysisId) {
    return (
      <View style={styles.container}>
        <OverlayHeader title="BEST&WORST" />
        <View style={styles.centered}>
          <Text style={styles.errorText}>분석 ID가 없습니다.</Text>
        </View>
      </View>
    );
  }

  if (isLoading) {
    return (
      <View style={styles.container}>
        <OverlayHeader title="BEST&WORST" />
        <View style={styles.centered}>
          <ActivityIndicator color="#DFFF00" size="large" />
        </View>
      </View>
    );
  }

  if (error) {
    return (
      <View style={styles.container}>
        <OverlayHeader title="BEST&WORST" />
        <View style={styles.centered}>
          <Text style={styles.errorText}>분석 결과를 불러오지 못했습니다.</Text>
          <TouchableOpacity style={styles.retryButton} onPress={() => void refetch()}>
            <Text style={styles.retryText}>다시 시도</Text>
          </TouchableOpacity>
        </View>
      </View>
    );
  }

  const heroBest = bestItems[0];
  const heroWorst = worstItems[0];
  const miniBest = bestItems.slice(1);
  const miniWorst = worstItems.slice(1);
  const headerWannabeName = matchedWannabeName || resolvedWannabeName || '워너비';
  const isEmpty = bestItems.length === 0 && worstItems.length === 0;

  if (isEmpty) {
    return (
      <View style={styles.container}>
        <OverlayHeader title="BEST&WORST" />
        <View style={styles.centered}>
          <Text style={styles.errorText}>
            정확한 분석이 어렵습니다. 다른 영상으로 업로드해주세요.
          </Text>
        </View>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <OverlayHeader title="BEST&WORST" subtitle={headerWannabeName} />
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        {heroBest && (
          <View style={styles.section}>
            <View style={styles.sectionLabel}>
              <View style={[styles.sectionDot, styles.bestDot]} />
              <Text style={styles.sectionTitle}>BEST</Text>
            </View>
            <HeroCard item={heroBest} analysisId={resolvedAnalysisId} />
            {miniBest.map((item) => (
              <MiniCard key={item.subAnalysisId} item={item} analysisId={resolvedAnalysisId} />
            ))}
          </View>
        )}

        {heroWorst && (
          <View style={styles.section}>
            <View style={styles.sectionLabel}>
              <View style={[styles.sectionDot, styles.worstDot]} />
              <Text style={[styles.sectionTitle, styles.worstTitle]}>WORST</Text>
            </View>
            <HeroCard item={heroWorst} analysisId={resolvedAnalysisId} />
            {miniWorst.map((item) => (
              <MiniCard key={item.subAnalysisId} item={item} analysisId={resolvedAnalysisId} />
            ))}
          </View>
        )}
      </ScrollView>
    </View>
  );
}
