import { useState } from 'react';
import {
  View,
  Text,
  FlatList,
  ActivityIndicator,
  TouchableOpacity,
  RefreshControl,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useAnalysesList } from '@/features/analyses/hooks/useAnalysesList';
import { useUserMe } from '@/features/user/hooks/useUserMe';
import { AnalysisItemRow } from './AnalysisItemRow';
import { NoAnalysesView } from './NoAnalysesView';
import type { AnalysisListItemDto } from '@/entities/analysis/types/analysisList';
import { styles } from './AnalysesPage.styles';

const ITEM_HEIGHT = 68 + 10; // height + marginBottom
const LIST_MAX_HEIGHT = 6 * ITEM_HEIGHT + 8; // 6 items + paddingTop

export function AnalysesPage() {
  const { items, isLoading, isFetchingMore, error, refetch, fetchMore, hasMore } =
    useAnalysesList();
  const { nickname } = useUserMe();
  const insets = useSafeAreaInsets();
  const [isAtEnd, setIsAtEnd] = useState(false);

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
          renderItem={({ item, index }) => <AnalysisItemRow item={item} isFirst={index === 0} />}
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
    </View>
  );
}
