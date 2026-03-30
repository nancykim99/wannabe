import PretendardThin from '@assets/fonts/Pretendard-Thin.otf';
import PretendardExtraLight from '@assets/fonts/Pretendard-ExtraLight.otf';
import PretendardLight from '@assets/fonts/Pretendard-Light.otf';
import PretendardRegular from '@assets/fonts/Pretendard-Regular.otf';
import PretendardMedium from '@assets/fonts/Pretendard-Medium.otf';
import PretendardSemiBold from '@assets/fonts/Pretendard-SemiBold.otf';
import PretendardBold from '@assets/fonts/Pretendard-Bold.otf';
import PretendardExtraBold from '@assets/fonts/Pretendard-ExtraBold.otf';
import PretendardBlack from '@assets/fonts/Pretendard-Black.otf';

export const fonts = {
  'Pretendard-Thin': PretendardThin,
  'Pretendard-ExtraLight': PretendardExtraLight,
  'Pretendard-Light': PretendardLight,
  'Pretendard-Regular': PretendardRegular,
  'Pretendard-Medium': PretendardMedium,
  'Pretendard-SemiBold': PretendardSemiBold,
  'Pretendard-Bold': PretendardBold,
  'Pretendard-ExtraBold': PretendardExtraBold,
  'Pretendard-Black': PretendardBlack,
} as const;

export type FontName = keyof typeof fonts;
