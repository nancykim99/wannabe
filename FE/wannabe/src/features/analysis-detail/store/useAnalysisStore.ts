import { create } from 'zustand';

type AnalysisState = {
  currentTime: number;
  playbackRate: number;
  currentPhase: string | null;
  setCurrentTime: (time: number) => void;
  setPlaybackRate: (rate: number) => void;
  setCurrentPhase: (phase: string | null) => void;
};

export const useAnalysisStore = create<AnalysisState>((set) => ({
  currentTime: 0,
  playbackRate: 1,
  currentPhase: null,
  setCurrentTime: (time) => set({ currentTime: time }),
  setPlaybackRate: (rate) => set({ playbackRate: rate }),
  setCurrentPhase: (phase) => set({ currentPhase: phase }),
}));
