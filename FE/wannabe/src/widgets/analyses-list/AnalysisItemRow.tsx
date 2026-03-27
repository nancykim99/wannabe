import { useEffect, useRef } from 'react';
import { Animated, Text, TouchableOpacity, View } from 'react-native';
import { Image } from 'expo-image';
import { useRouter } from 'expo-router';
import type { AnalysisListItemDto } from '@/entities/analysis/types/analysisList';
import { getWannabeAsset } from '@/shared/lib/wannabeAssets';
import { GlassCard } from './GlassCard';
import { styles } from './AnalysisItemRow.styles';

type Props = {
  item: AnalysisListItemDto;
  isFirst: boolean;
  onUnavailableTap?: (message: string) => void;
};

function YellowFillBg({ pct }: { pct: number }) {
  const animatedWidth = useRef(new Animated.Value(pct)).current;

  useEffect(() => {
    Animated.timing(animatedWidth, {
      toValue: pct,
      duration: 500,
      useNativeDriver: false,
    }).start();
  }, [animatedWidth, pct]);

  return (
    <Animated.View
      style={[
        { position: 'absolute', top: 0, bottom: 0, left: 0 },
        {
          backgroundColor: 'rgba(191, 255, 0, 0.38)',
          width: animatedWidth.interpolate({
            inputRange: [0, 100],
            outputRange: ['0%', '100%'],
          }),
        },
      ]}
    />
  );
}

function ProgressBadge({ pct, isFirst }: { pct: number; isFirst: boolean }) {
  const animatedWidth = useRef(new Animated.Value(pct)).current;

  useEffect(() => {
    Animated.timing(animatedWidth, {
      toValue: pct,
      duration: 400,
      useNativeDriver: false,
    }).start();
  }, [animatedWidth, pct]);

  return (
    <View style={styles.progressContainer}>
      <View
        style={[
          styles.progressTrack,
          { backgroundColor: isFirst ? 'rgba(0,0,0,0.15)' : 'rgba(255,255,255,0.2)' },
        ]}
      >
        <Animated.View
          style={[
            styles.progressFill,
            {
              backgroundColor: isFirst ? 'rgba(0,0,0,0.45)' : '#DFFF00',
              width: animatedWidth.interpolate({
                inputRange: [0, 100],
                outputRange: ['0%', '100%'],
              }),
            },
          ]}
        />
      </View>
      <Text style={[styles.progressText, { color: isFirst ? '#1a2000' : '#DFFF00' }]}>
        {Math.round(pct)}%
      </Text>
    </View>
  );
}

function StatusBadge({
  status,
  isFirst,
}: {
  status: AnalysisListItemDto['status'];
  isFirst: boolean;
}) {
  const configMap: Record<
    AnalysisListItemDto['status'],
    { label: string; backgroundColor: string; color: string }
  > = {
    SUCCEEDED: {
      label: '분석 완료',
      backgroundColor: isFirst ? 'transparent' : '#DFFF00',
      color: isFirst ? '#1a2000' : '#000',
    },
    QUEUED: {
      label: '대기 중',
      backgroundColor: isFirst ? 'rgba(0,0,0,0.15)' : 'rgba(80,80,80,0.8)',
      color: isFirst ? '#1a2000' : '#fff',
    },
    UPLOADING: {
      label: '업로드 중',
      backgroundColor: isFirst ? 'rgba(0,0,0,0.15)' : 'rgba(80,80,80,0.8)',
      color: isFirst ? '#1a2000' : '#fff',
    },
    UPLOADED: {
      label: '업로드 완료',
      backgroundColor: isFirst ? 'rgba(0,0,0,0.15)' : 'rgba(80,80,80,0.8)',
      color: isFirst ? '#1a2000' : '#fff',
    },
    PROCESSING: {
      label: '분석 중',
      backgroundColor: isFirst ? 'rgba(0,0,0,0.15)' : 'rgba(80,80,80,0.8)',
      color: isFirst ? '#1a2000' : '#fff',
    },
    FAILED: { label: '실패', backgroundColor: 'rgba(255,60,60,0.2)', color: '#ff8888' },
    CANCELLED: {
      label: '취소됨',
      backgroundColor: 'rgba(80,80,80,0.5)',
      color: 'rgba(255,255,255,0.7)',
    },
  };

  const config = configMap[status];

  if (isFirst && status === 'SUCCEEDED') {
    return (
      <Text style={[styles.badgeText, { color: config.color, fontSize: 12 }]}>{config.label}</Text>
    );
  }

  return (
    <View style={[styles.badge, { backgroundColor: config.backgroundColor }]}>
      <Text style={[styles.badgeText, { color: config.color }]}>{config.label}</Text>
    </View>
  );
}

export function AnalysisItemRow({ item, isFirst, onUnavailableTap }: Props) {
  const router = useRouter();
  const canTap = item.status === 'SUCCEEDED';
  const isProcessing =
    item.status === 'QUEUED' ||
    item.status === 'PROCESSING' ||
    item.status === 'UPLOADING' ||
    item.status === 'UPLOADED';
  const pct = item.progress_pct ?? 0;
  const wannabeAsset = getWannabeAsset(item.wannabe_id);

  const fillPct = isFirst ? (item.status === 'SUCCEEDED' ? 100 : isProcessing ? pct : 0) : 0;

  const hasDarkText = isFirst && (item.status === 'SUCCEEDED' || isProcessing);
  const textColor = hasDarkText ? '#1a2000' : '#ffffff';
  const subTextColor = hasDarkText ? 'rgba(0,0,0,0.45)' : 'rgba(255,255,255,0.5)';

  const d = new Date(item.created_at);
  const pad = (n: number) => String(n).padStart(2, '0');
  const formattedDate = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;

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
      {!isFirst && isProcessing ? (
        <ProgressBadge pct={pct} isFirst={isFirst} />
      ) : (
        <StatusBadge status={item.status} isFirst={isFirst} />
      )}
    </View>
  );

  return (
    <View
      style={[
        styles.item,
        isFirst ? styles.firstItem : styles.normalItem,
        isFirst && { backgroundColor: '#ffffffd4' },
      ]}
    >
      <TouchableOpacity
        style={styles.touchable}
        onPress={() => {
          if (!canTap) {
            onUnavailableTap?.('분석이 아직 완료되지 않았습니다.');
            return;
          }

          router.push({
            pathname: '/analyses/[analysisId]',
            params: { analysisId: item.total_analysis_id, wannabeName: item.wannabe_name ?? '' },
          });
        }}
        disabled={!canTap}
        activeOpacity={canTap ? 0.7 : 1}
      >
        {isFirst && <YellowFillBg pct={fillPct} />}
        <GlassCard hasBackground>
          <View style={styles.content}>{rowContent}</View>
        </GlassCard>
      </TouchableOpacity>
    </View>
  );
}
