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

function PulseDot({ color }: { color: string }) {
  const scale = useRef(new Animated.Value(1)).current;
  const opacity = useRef(new Animated.Value(1)).current;

  useEffect(() => {
    Animated.loop(
      Animated.parallel([
        Animated.sequence([
          Animated.timing(scale, { toValue: 1.6, duration: 600, useNativeDriver: true }),
          Animated.timing(scale, { toValue: 1, duration: 600, useNativeDriver: true }),
        ]),
        Animated.sequence([
          Animated.timing(opacity, { toValue: 0.25, duration: 600, useNativeDriver: true }),
          Animated.timing(opacity, { toValue: 1, duration: 600, useNativeDriver: true }),
        ]),
      ]),
    ).start();
  }, [scale, opacity]);

  return (
    <Animated.View
      style={{
        width: 6,
        height: 6,
        borderRadius: 3,
        backgroundColor: color,
        transform: [{ scale }],
        opacity,
      }}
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
  const inProgressColor = isDark ? '#1a2000' : '#DFFF00';
  const inProgressBg = isDark ? 'rgba(0,0,0,0.12)' : 'rgba(223,255,0,0.15)';

  if (IN_PROGRESS_STATUSES.has(status as AnalysisStatus)) {
    return (
      <View style={[styles.badge, styles.badgeRow, { backgroundColor: inProgressBg }]}>
        <PulseDot color={inProgressColor} />
        <Text style={[styles.badgeText, { color: inProgressColor }]}>분석중</Text>
      </View>
    );
  }

  const config = {
    SUCCEEDED: {
      label: '분석 완료',
      backgroundColor: isDark ? 'rgba(0,0,0,0.15)' : '#DFFF00',
      color: isDark ? '#1a2000' : '#000',
    },
    QUEUED: { label: '대기 중', backgroundColor: 'rgba(80,80,80,0.8)', color: '#fff' },
    FAILED: { label: '실패', backgroundColor: 'rgba(255,60,60,0.2)', color: '#ff8888' },
    CANCELLED: {
      label: '취소됨',
      backgroundColor: 'rgba(80,80,80,0.5)',
      color: 'rgba(255,255,255,0.7)',
    },
  }[status as 'SUCCEEDED' | 'QUEUED' | 'FAILED' | 'CANCELLED'];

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
    <View style={[styles.shadowWrapper, isFirst ? styles.firstItem : styles.normalItem]}>
      <View style={styles.item}>
        <TouchableOpacity
          style={styles.touchable}
          onPress={() => {
            if (canTap) {
              router.push(`/analyses/${item.total_analysis_id}`);
            } else if (isProcessing) {
              onUnavailableTap?.('분석 결과를 아직 조회할 수 없습니다.');
            } else if (item.status === 'QUEUED') {
              onUnavailableTap?.('분석 대기 중입니다. 잠시 후 다시 확인해주세요.');
            } else if (item.status === 'FAILED') {
              onUnavailableTap?.('분석에 실패했습니다. 영상을 다시 업로드해주세요.');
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
    </View>
  );
}
