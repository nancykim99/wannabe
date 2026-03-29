import { useEffect, useState } from 'react';
import { ActivityIndicator, Text, TouchableOpacity, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { Image } from 'expo-image';
import { LinearGradient } from 'expo-linear-gradient';
import { router } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useSubmitAnalysis } from '@/features/create-analysis/hooks/useSubmitAnalysis';
import { useWannabeList } from '@/features/create-analysis/hooks/useWannabeList';
import { useWannabeSelect } from '@/features/create-analysis/hooks/useWannabeSelect';
import { getWannabeAsset } from '@/shared/lib/wannabeAssets';
import OverlayHeader from '@/shared/ui/header/OverlayHeader';
import StepProgressBar from '@/shared/ui/step-progress/StepProgressBar';
import WannabeCardList from '@/widgets/wannabe-card-list/ui/WannabeCardList';
import { styles } from './WannabeSelectPage.styles';

export default function WannabeSelectPage() {
  const [selectedId, setSelectedId] = useState<string>('');
  const insets = useSafeAreaInsets();

  const { wannabeList, isLoading } = useWannabeList();
  const { saveWannabe } = useWannabeSelect({ selectedId, wannabeList });
  const { handleAnalyze } = useSubmitAnalysis();

  useEffect(() => {
    if (wannabeList.length > 0 && !selectedId) {
      setSelectedId(wannabeList[0].id);
    }
  }, [selectedId, wannabeList]);

  const onPressAnalyze = () => {
    saveWannabe();
    handleAnalyze();
    router.dismissAll();
    router.navigate({ pathname: '/analyses', params: { toast: 'analyzing' } });
  };

  const courtImage = getWannabeAsset(selectedId)?.profile_court_image;

  return (
    <View style={styles.container}>
      {courtImage && (
        <Image source={courtImage} style={styles.backgroundImage} contentFit="cover" />
      )}
      <LinearGradient
        colors={['rgba(0, 0, 0, 1)', 'rgba(255, 255, 255, 0)']}
        style={styles.backgroundOverlay}
      />
      <OverlayHeader title="워너비 선택" subtitle="워너비를 선택해주세요." />
      <StepProgressBar current={3} total={3} />

      <View style={styles.content}>
        {isLoading ? (
          <ActivityIndicator style={styles.loader} />
        ) : (
          <WannabeCardList data={wannabeList} selectedId={selectedId} onSelectId={setSelectedId} />
        )}
      </View>

      <View style={[styles.footer, { paddingBottom: insets.bottom + 20 }]}>
        {/* OnPress : 웹의 onClick 역할. 사용자가 탭했을 때 실행할 함수 전달. */}
        <TouchableOpacity style={styles.analyzeButton} activeOpacity={0.7} onPress={onPressAnalyze}>
          <Text style={styles.analyzeButtonText}>분석을 시작합니다</Text>
          <Ionicons name="chevron-forward-circle" size={28} color="#DFFF00" />
        </TouchableOpacity>
      </View>
    </View>
  );
}
