import { useEffect, useRef, useState, useCallback } from 'react';
import {
  Animated,
  View,
  Text,
  FlatList,
  ActivityIndicator,
  TouchableOpacity,
  RefreshControl,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useAnalysesList, PAGE_SIZE } from '@/features/analyses/hooks/useAnalysesList';
import { useUserMe } from '@/features/user/hooks/useUserMe';
import { AnalysisItemRow } from './AnalysisItemRow';
import { NoAnalysesView } from './NoAnalysesView';
import type { AnalysisListItemDto } from '@/entities/analysis/types/analysisList';
import { styles } from './AnalysesPage.styles';

const ITEM_HEIGHT = 68 + 10; // height + marginBottom
const LIST_MAX_HEIGHT = PAGE_SIZE * ITEM_HEIGHT + 8; // PAGE_SIZE items + paddingTop

export function AnalysesPage() {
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
  } = useAnalysesList();
  const { nickname } = useUserMe();
  const insets = useSafeAreaInsets();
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
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Analyses</Text>
        {nickname !== null && <Text style={styles.nickname}>{nickname}님,</Text>}
        <Text style={styles.greetingText}>오늘도 좋은 경기였어요!</Text>
      </View>

      <View style={[styles.listWrapper, { maxHeight: LIST_MAX_HEIGHT }]}>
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
          onEndReachedThreshold={0.2}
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
        <>
          <LinearGradient
            colors={['transparent', 'rgba(15,27,42,0.92)']}
            style={[styles.bottomBlur, { bottom: 100 }]}
            pointerEvents="none"
          />
          <LinearGradient
            colors={['rgba(223,255,0,0)', 'rgba(223,255,0,1)']}
            style={[styles.bottomFade, { bottom: 0 }]}
            pointerEvents="none"
          />
        </>
      )}

      <View style={{ height: insets.bottom }} />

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
