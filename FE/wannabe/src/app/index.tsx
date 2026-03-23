import { Redirect } from 'expo-router';
import {
  STATIC_TOTAL_ANALYSIS_ID,
  STATIC_SUB_ANALYSIS_ID,
} from '@/features/analysis-detail/hooks/useAnalysisDetail';

export default function Index() {
  return <Redirect href={`/analyses/${STATIC_TOTAL_ANALYSIS_ID}/${STATIC_SUB_ANALYSIS_ID}`} />;
}
