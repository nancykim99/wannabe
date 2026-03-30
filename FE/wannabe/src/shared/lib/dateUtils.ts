/** Unix ms 타임스탬프 → "YYYY-MM-DD 분석" 형식 */
export function toAnalysisName(recordedAtMs: number): string {
  const date = new Date(recordedAtMs);
  const yyyy = date.getFullYear();
  const mm = String(date.getMonth() + 1).padStart(2, '0');
  const dd = String(date.getDate()).padStart(2, '0');
  return `${yyyy}-${mm}-${dd} 분석`;
}
