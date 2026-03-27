import { View, Text, TouchableOpacity, Image } from 'react-native';
import { Ionicons } from '@expo/vector-icons';

import { useVideoUpload } from '@/features/create-analysis/hooks/useVideoUpload';
import OverlayHeader from '@/shared/ui/header/OverlayHeader';
import { ACCENT, styles } from './UploadPage.styles';

export default function UploadPage() {
  const { pickVideo } = useVideoUpload();

  return (
    <View style={styles.container}>
      <OverlayHeader title="영상 업로드" subtitle="서브 동작 전체가 담긴 영상을 업로드해주세요" />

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
        </View>

        {/* 구도 가이드 이미지 */}
        <Image
          // eslint-disable-next-line @typescript-eslint/no-require-imports
          source={require('@/../assets/images/camera_guide.png')}
          style={styles.guideImage}
          resizeMode="contain"
        />
      </View>

      {/* ── 업로드 버튼 (하단 고정) ── */}
      <View style={styles.footer}>
        <TouchableOpacity style={styles.uploadButton} onPress={pickVideo} activeOpacity={0.85}>
          <Ionicons
            name="cloud-upload-outline"
            size={20}
            color="#0A0F1E"
            style={{ marginRight: 8 }}
          />
          <Text style={styles.uploadButtonText}>갤러리에서 영상 선택</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}

const TIPS = [
  '전신(머리~발)이 모두 보이게 촬영해주세요.',
  '서브 동작 전체를 한 번에 촬영해주세요.',
  '코트 라인이 보이도록 거리 확보 해주세요.',
  '카메라 고정하여 촬영해주세요.',
  'MP4 형식 권장드립니다.',
];
