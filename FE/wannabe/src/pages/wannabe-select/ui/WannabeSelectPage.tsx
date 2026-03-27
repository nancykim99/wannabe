import { useEffect, useState } from 'react';
import { ActivityIndicator, Text, TouchableOpacity, View } from 'react-native';
import { router } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useSubmitAnalysis } from '@/features/create-analysis/hooks/useSubmitAnalysis';
import { useWannabeList } from '@/features/create-analysis/hooks/useWannabeList';
import { useWannabeSelect } from '@/features/create-analysis/hooks/useWannabeSelect';
import OverlayHeader from '@/shared/ui/header/OverlayHeader';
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
    router.navigate('/analyses');
  };

  return (
    <View style={styles.container}>
      <View style={styles.content}>
        <Text style={styles.subtitle}>워너비를 선택해주세요.</Text>
        {isLoading ? (
          <ActivityIndicator style={styles.loader} />
        ) : (
          <WannabeCardList data={wannabeList} selectedId={selectedId} onSelectId={setSelectedId} />
        )}
      </View>

      <View style={[styles.footer, { paddingBottom: insets.bottom + 20 }]}>
        {/* OnPress : 웹의 onClick 역할. 사용자가 탭했을 때 실행할 함수 전달. */}
        <TouchableOpacity style={styles.analyzeButton} activeOpacity={0.8} onPress={onPressAnalyze}>
          <Text style={styles.analyzeButtonText}>분석</Text>
        </TouchableOpacity>
      </View>

      <OverlayHeader title="워너비 선택" />
    </View>
  );
}
