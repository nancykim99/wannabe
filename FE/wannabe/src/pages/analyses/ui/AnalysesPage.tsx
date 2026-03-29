import { useCallback, useEffect, useRef, useState } from 'react';
import {
  ActivityIndicator,
  Animated,
  FlatList,
  RefreshControl,
  Text,
  TouchableOpacity,
  View,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { useIsFocused, useLocalSearchParams } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import type { AnalysisListItemDto } from '@/entities/analysis/types/analysisList';
import { useAnalysesList } from '@/features/analyses/hooks/useAnalysesList';
import { useUserMe } from '@/features/user/hooks/useUserMe';
import OverlayHeader from '@/shared/ui/header/OverlayHeader';
import { AnalysisItemRow } from '@/widgets/analyses-list/AnalysisItemRow';
import { NoAnalysesView } from './NoAnalysesView';
import { styles } from './AnalysesPage.styles';

export function AnalysesPage() {
  const isFocused = useIsFocused();
  const {
    items,
    isLoading,
    isFetchingMore,
    error,
    refetch,
    fetchMore,
    hasMore,
    recentlyFailed,
    clearRecentlyFailed,
  } = useAnalysesList({ enabled: isFocused });
  const { nickname } = useUserMe();
  const insets = useSafeAreaInsets();
  const { toast } = useLocalSearchParams<{ toast?: string }>();
  const [isAtEnd, setIsAtEnd] = useState(false);
  const [toastMessage, setToastMessage] = useState('');
  const toastOpacity = useRef(new Animated.Value(0)).current;
  const toastTranslateY = useRef(new Animated.Value(20)).current;

  const showToast = useCallback(
    (message: string) => {
      setToastMessage(message);
      Animated.sequence([
        Animated.parallel([
          Animated.timing(toastOpacity, { toValue: 1, duration: 350, useNativeDriver: true }),
          Animated.timing(toastTranslateY, { toValue: 0, duration: 350, useNativeDriver: true }),
        ]),
        Animated.delay(3000),
        Animated.parallel([
          Animated.timing(toastOpacity, { toValue: 0, duration: 350, useNativeDriver: true }),
          Animated.timing(toastTranslateY, { toValue: 20, duration: 350, useNativeDriver: true }),
        ]),
      ]).start(() => setToastMessage(''));
    },
    [toastOpacity, toastTranslateY],
  );

  useEffect(() => {
    if (toast === 'analyzing') {
      showToast('경기 분석을 시작합니다!');
      void refetch();
    }
  }, [toast, showToast, refetch]);

  useEffect(() => {
    if (recentlyFailed.length === 0) return;

    const message =
      recentlyFailed.length === 1
        ? '분석 처리 중 문제가 발생했습니다.'
        : `${recentlyFailed.length}개의 분석에서 문제가 발생했습니다.`;

    showToast(message);
    clearRecentlyFailed();
  }, [recentlyFailed, clearRecentlyFailed, showToast]);

  if (isLoading && items.length === 0) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator color="#DFFF00" size="large" />
      </View>
    );
  }

  if (error) {
    return (
      <View style={styles.centered}>
        <Text style={styles.errorText}>목록을 불러오지 못했습니다.</Text>
        <TouchableOpacity style={styles.retryButton} onPress={refetch}>
          <Text style={styles.retryText}>다시 시도</Text>
        </TouchableOpacity>
      </View>
    );
  }

  if (items.length === 0) {
    return <NoAnalysesView />;
  }

  return (
    <View style={styles.container}>
      <OverlayHeader title="분석 목록">
        {nickname !== null && <Text style={styles.nickname}>{nickname}님,</Text>}
        <Text style={styles.greetingText}>오늘도 좋은 경기였어요!</Text>
      </OverlayHeader>

      <View style={[styles.listWrapper, { flex: 1 }]}>
        <FlatList
          data={items}
          keyExtractor={(item: AnalysisListItemDto) => item.total_analysis_id}
          renderItem={({ item, index }) => (
            <AnalysisItemRow item={item} isFirst={index === 0} onUnavailableTap={showToast} />
          )}
          ListFooterComponent={
            isFetchingMore ? (
              <ActivityIndicator color="#DFFF00" style={styles.footerLoader} />
            ) : null
          }
          contentContainerStyle={[styles.listContent, { paddingBottom: 40 }]}
          onEndReached={() => {
            setIsAtEnd(true);
            if (hasMore && !isFetchingMore) fetchMore();
          }}
          onScrollBeginDrag={() => setIsAtEnd(false)}
          onEndReachedThreshold={0.1}
          showsVerticalScrollIndicator={false}
          refreshControl={
            <RefreshControl
              refreshing={isLoading}
              onRefresh={refetch}
              tintColor="#DFFF00"
              colors={['#DFFF00']}
            />
          }
        />
      </View>

      {items.length > 6 && !isAtEnd && (
        <LinearGradient
          colors={['transparent', 'rgba(145, 170, 0, 0.45)', 'rgba(154, 181, 0, 0.92)']}
          style={styles.bottomBlur}
          pointerEvents="none"
        />
      )}

      {toastMessage !== '' && (
        <Animated.View
          style={[
            styles.toast,
            { bottom: insets.bottom + 16 },
            { opacity: toastOpacity, transform: [{ translateY: toastTranslateY }] },
          ]}
          pointerEvents="none"
        >
          <Text style={styles.toastText}>{toastMessage}</Text>
        </Animated.View>
      )}
    </View>
  );
}
