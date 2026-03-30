import { View, Text, TouchableOpacity, Image } from 'react-native';
import { Image as ExpoImage } from 'expo-image';
import { LinearGradient } from 'expo-linear-gradient';
import { Ionicons } from '@expo/vector-icons';

import uploadCourtImage from '@/../assets/images/upload_court_image.png';

import { useVideoUpload } from '@/features/create-analysis/hooks/useVideoUpload';
import OverlayHeader from '@/shared/ui/header/OverlayHeader';
import StepProgressBar from '@/shared/ui/step-progress/StepProgressBar';
import { ACCENT, styles } from './UploadPage.styles';

export default function UploadPage() {
  const { pickVideo } = useVideoUpload();

  return (
    <View style={styles.container}>
      <ExpoImage source={uploadCourtImage} style={styles.backgroundImage} contentFit="cover" />
      <LinearGradient
        colors={['rgba(0, 0, 0, 1)', 'rgba(255, 255, 255, 0)']}
        style={styles.backgroundOverlay}
      />
      <OverlayHeader title="영상 업로드" subtitle="랠리 전체가 담긴 영상을 업로드해주세요" />
      <StepProgressBar current={1} total={3} />

      {/* ── 콘텐츠 영역 ── */}
      <View style={styles.content}>
        {/* 촬영 팁 */}
        <View style={styles.tipsCard}>
          <Text style={styles.cardTitle}>촬영 팁</Text>
          {TIPS.map((tip) => (
            <View key={tip} style={styles.tipRow}>
              <View style={styles.tipIconWrapper}>
                <Ionicons name="checkmark" size={11} color={ACCENT} />
              </View>
              <Text style={styles.tipText}>{tip}</Text>
            </View>
          ))}
          <LinearGradient
            colors={[
              'rgba(255, 255, 255, 0.18)',
              'rgba(255, 255, 255, 0.02)',
              'rgba(255, 255, 255, 0.12)',
            ]}
            start={{ x: 1, y: 0.5 }}
            end={{ x: 0, y: 0.5 }}
            style={styles.tipsGradient}
            pointerEvents="none"
          />
        </View>

        {/* 구도 가이드 이미지 */}
        <Image
          // eslint-disable-next-line @typescript-eslint/no-require-imports
          source={require('@/../assets/images/camera_guide.png')}
          style={styles.guideImage}
          resizeMode="contain"
        />
        <Text style={styles.guideLabel}>권장 촬영 구도</Text>
      </View>

      {/* ── 업로드 버튼 (하단 고정) ── */}
      <View style={styles.footer}>
        <TouchableOpacity style={styles.uploadButton} onPress={pickVideo} activeOpacity={0.7}>
          <Text style={styles.uploadButtonText}>갤러리에서 영상 선택</Text>
          <Ionicons name="chevron-up-circle" size={28} color="#DFFF00" />
        </TouchableOpacity>
      </View>
    </View>
  );
}

const TIPS = [
  '전신(머리~발)이 모두 보이게 촬영해주세요.',
  '코트 라인이 보이도록 거리 확보 해주세요.',
  '카메라 고정하여 촬영해주세요.',
];
