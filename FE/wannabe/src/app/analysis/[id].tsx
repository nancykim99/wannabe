import { SafeAreaView, StyleSheet } from 'react-native';
import VideoAreaSection from '@/components/analysis/VideoAreaSection';

export default function AnalysisDetailPage() {
  return (
    <SafeAreaView style={styles.container}>
      <VideoAreaSection />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0F172A',
  },
});
