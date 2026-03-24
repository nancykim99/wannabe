import { useState } from 'react';
import { Text, TouchableOpacity, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import nadalImage from '@/assets/images/wannabe/Rafael_Nadal.jpg';
import sabalenkaImage from '@/assets/images/wannabe/Aryna_Sabalenka.jpg';
import { useSubmitAnalysis } from '@/features/create-analysis/hooks/useSubmitAnalysis';
import { useWannabeSelect } from '@/features/create-analysis/hooks/useWannabeSelect';
import OverlayHeader from '@/shared/ui/header/OverlayHeader';
import WannabeCardList from '@/widgets/wannabe-card-list/ui/WannabeCardList';
import { WannabeItem } from '@/widgets/wannabe-card-list/model/types';
import { styles } from './WannabeSelectPage.styles';

const WANNABE_LIST: WannabeItem[] = [
  {
    id: 'aaaaaaaa-0000-0000-0000-000000000001',
    label: '라파엘 나달',
    imageSource: nadalImage,
  },
  {
    id: '2',
    label: '아리나 사바렌카',
    imageSource: sabalenkaImage,
  },
];

export default function WannabeSelectPage() {
  const [selectedId, setSelectedId] = useState<string>(WANNABE_LIST[0].id);
  const insets = useSafeAreaInsets();

  const { saveWannabe } = useWannabeSelect({ selectedId, wannabeList: WANNABE_LIST });
  const { handleAnalyze } = useSubmitAnalysis();

  const onPressAnalyze = () => {
    saveWannabe();
    handleAnalyze();
  };

  return (
    <View style={styles.container}>
      <View style={styles.content}>
        <Text style={styles.subtitle}>워너비를 선택해주세요.</Text>
        <WannabeCardList data={WANNABE_LIST} selectedId={selectedId} onSelectId={setSelectedId} />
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
