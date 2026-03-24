import { useRef, useEffect } from 'react';
import { View, Text, TouchableOpacity, Animated, StyleSheet } from 'react-native';
import { Image } from 'expo-image';
import { useRouter } from 'expo-router';
import type { AnalysisListItemDto } from '@/entities/analysis/types/analysisList';
import type { AnalysisStatus } from '@/entities/analysis/types/analysis';
import { getWannabeAsset } from '@/shared/lib/wannabeAssets';
import { GlassCard } from './GlassCard';
import { styles } from './AnalysisItemRow.styles';

const IN_PROGRESS_STATUSES = new Set<AnalysisStatus>(['UPLOADING', 'UPLOADED', 'PROCESSING']);

type Props = {
  item: AnalysisListItemDto;
  isFirst: boolean;
  onUnavailableTap?: (message: string) => void;
};

function YellowFillBg({ pct }: { pct: number }) {
  const animatedWidth = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    Animated.timing(animatedWidth, {
      toValue: pct,
      duration: 500,
      useNativeDriver: false,
    }).start();
  }, [pct, animatedWidth]);

  return (
    <Animated.View
      style={[
        { position: 'absolute', top: 0, bottom: 0, left: 0 },
        {
          backgroundColor: '#DFFF00',
          width: animatedWidth.interpolate({
            inputRange: [0, 100],
            outputRange: ['0%', '100%'],
          }),
        },
      ]}
    />
  );
}

function StatusBadge({
  status,
  isDark,
}: {
  status: AnalysisListItemDto['status'];
  isDark: boolean;
}) {
  const inProgressBadge = {
    label: '분석중',
    backgroundColor: isDark ? 'rgba(0,0,0,0.12)' : 'rgba(223,255,0,0.15)',
    color: isDark ? '#1a2000' : '#DFFF00',
  };

  const config = {
    SUCCEEDED: {
      label: '분석 완료',
      backgroundColor: isDark ? 'rgba(0,0,0,0.15)' : '#DFFF00',
      color: isDark ? '#1a2000' : '#000',
    },
    PROCESSING: inProgressBadge,
    UPLOADING: inProgressBadge,
    UPLOADED: inProgressBadge,
    QUEUED: { label: '대기 중', backgroundColor: 'rgba(80,80,80,0.8)', color: '#fff' },
    FAILED: { label: '실패', backgroundColor: 'rgba(255,60,60,0.2)', color: '#ff8888' },
    CANCELLED: {
      label: '취소됨',
      backgroundColor: 'rgba(80,80,80,0.5)',
      color: 'rgba(255,255,255,0.7)',
    },
  }[status];

  if (!config) return null;

  return (
    <View style={[styles.badge, { backgroundColor: config.backgroundColor }]}>
      <Text style={[styles.badgeText, { color: config.color }]}>{config.label}</Text>
    </View>
  );
}

export function AnalysisItemRow({ item, isFirst, onUnavailableTap }: Props) {
  const router = useRouter();
  const canTap = item.status === 'SUCCEEDED';
  const isProcessing = IN_PROGRESS_STATUSES.has(item.status);
  const pct = item.progress_pct ?? 0;
  const wannabeAsset = getWannabeAsset(item.wannabe_id);

  const isFirstProcessing = isFirst && isProcessing;
  const isFirstSucceeded = isFirst && item.status === 'SUCCEEDED';
  const isDark = isFirstProcessing || isFirstSucceeded;
  const fillPct = isFirstSucceeded ? 100 : isFirstProcessing ? pct : 0;
  const textColor = isDark ? '#1a2000' : '#ffffff';
  const subTextColor = isDark ? 'rgba(0,0,0,0.45)' : 'rgba(255,255,255,0.5)';

  const formattedDate = new Date(item.created_at).toLocaleDateString('ko-KR', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  });

  const rowContent = (
    <View style={styles.row}>
      {wannabeAsset?.profile_image_mini ? (
        <Image
          source={wannabeAsset.profile_image_mini}
          style={styles.thumbnail}
          contentFit="cover"
        />
      ) : (
        <View style={styles.thumbnail} />
      )}
      <View style={styles.info}>
        <Text style={[styles.title, { color: textColor }]} numberOfLines={1}>
          {item.analysis_name ?? item.wannabe_name ?? '분석'}
        </Text>
        <Text style={[styles.date, { color: subTextColor }]}>{formattedDate}</Text>
      </View>
      <StatusBadge status={item.status} isDark={isDark} />
    </View>
  );

  return (
    <View style={[styles.item, isFirst ? styles.firstItem : styles.normalItem]}>
      <TouchableOpacity
        style={styles.touchable}
        onPress={() => {
          if (canTap) {
            router.push(`/analyses/${item.total_analysis_id}`);
          } else if (isProcessing) {
            onUnavailableTap?.('분析 결과를 아직 조회할 수 없습니다.');
          } else if (item.status === 'QUEUED') {
            onUnavailableTap?.('분析 대기 중입니다. 잠시 후 다시 확인해주세요.');
          } else if (item.status === 'FAILED') {
            onUnavailableTap?.('분析에 실패했습니다. 영상을 다시 업로드해주세요.');
          }
        }}
        activeOpacity={canTap || item.status === 'QUEUED' || item.status === 'FAILED' ? 0.7 : 1}
      >
        {isFirstProcessing && (
          <View style={[StyleSheet.absoluteFill, { backgroundColor: '#ffffff' }]} />
        )}
        {isFirst && <YellowFillBg pct={fillPct} />}
        <GlassCard hasBackground>
          <View style={styles.content}>{rowContent}</View>
        </GlassCard>
      </TouchableOpacity>
    </View>
  );
}
