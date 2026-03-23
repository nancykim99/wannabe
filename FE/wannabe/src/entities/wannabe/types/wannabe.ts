import type { ApiResponse } from '@/entities/analysis/types/analysis';

export type WannabeDto = {
  wannabe_id: string;
  name: string;
  nationality: string;
  handedness: 'RIGHT' | 'LEFT';
  gender: 'MALE' | 'FEMALE';
};

export type WannabeListResponseDto = ApiResponse<WannabeDto[]>;
