import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import type {
  UIState,
  SearchRequest,
  SearchResponse,
  UIPreferences,
  SearchHistoryItem,
  UserSlots,
} from '@/types';

interface AppStore extends UIState {
  // Actions
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  setResults: (results: SearchResponse | null) => void;
  setCurrentSearch: (search: SearchRequest | null) => void;
  addToHistory: (query: string) => void;
  clearHistory: () => void;
  updateUIPreferences: (preferences: Partial<UIPreferences>) => void;
  setTutorialCompleted: (completed: boolean) => void;
  unlockPremiumFeatures: () => void;

  // Accessibility & preferences
  toggleCompact: () => void;
  toggleHighContrast: () => void;
  toggleSound: () => void;

  // Search state
  searchQuery: string;
  setSearchQuery: (query: string) => void;
  userSlots: UserSlots;
  setUserSlots: (slots: UserSlots) => void;

  // Real-time features
  isVoiceSearchActive: boolean;
  setVoiceSearchActive: (active: boolean) => void;

  // Performance tracking
  lastSearchTime: number;
  setLastSearchTime: (time: number) => void;

  // AI insights
  aiInsights: string[];
  addAIInsight: (insight: string) => void;
  clearAIInsights: () => void;
}

const defaultUIPreferences: UIPreferences = {
  theme: 'light', // Changed to light (ultra-professional)
  language: 'fr',
  animation_speed: 'normal',
  sound_enabled: false, // Changed to false (professional default)
  notifications_enabled: true,
  compact_mode: false,
  ai_explanations_enabled: true,
};

export const useAppStore = create<AppStore>()(
  persist(
    (set) => ({
      // Initial state
      isLoading: false,
      error: undefined,
      search_history: [],
      current_search: undefined,
      results: undefined,
      ui_preferences: defaultUIPreferences,
      tutorial_completed: false,
      premium_features_unlocked: true, // Always unlocked

      // Search state
      searchQuery: '',
      userSlots: {},

      // Real-time features
      isVoiceSearchActive: false,

      // Performance tracking
      lastSearchTime: 0,

      // AI insights
      aiInsights: [],

      // Actions
      setLoading: (loading) => set({ isLoading: loading }),

      setError: (error) => set({ error: error || undefined }),

      setResults: (results) => set({ results: results || undefined }),

      setCurrentSearch: (search) => set({ current_search: search || undefined }),

      addToHistory: (query) =>
        set((state) => {
          const item: SearchHistoryItem = {
            id: `${Date.now()}_${Math.random()}`,
            query,
            timestamp: new Date(),
            results_count: state.results?.items?.length || 0,
          };
          return {
            search_history: [item, ...state.search_history.slice(0, 49)], // Keep last 50
          };
        }),

      clearHistory: () => set({ search_history: [] }),

      updateUIPreferences: (preferences) =>
        set((state) => ({
          ui_preferences: { ...state.ui_preferences, ...preferences },
        })),

      setTutorialCompleted: (completed) => set({ tutorial_completed: completed }),

      unlockPremiumFeatures: () => set({ premium_features_unlocked: true }),

      setSearchQuery: (query) => set({ searchQuery: query }),

      setUserSlots: (slots) => set({ userSlots: slots }),

      setVoiceSearchActive: (active) => set({ isVoiceSearchActive: active }),

      setLastSearchTime: (time) => set({ lastSearchTime: time }),

      addAIInsight: (insight) =>
        set((state) => ({
          aiInsights: [insight, ...state.aiInsights.slice(0, 9)], // Keep last 10
        })),

      clearAIInsights: () => set({ aiInsights: [] }),

      toggleCompact: () =>
        set((state) => ({
          ui_preferences: {
            ...state.ui_preferences,
            compact_mode: !state.ui_preferences.compact_mode,
          },
        })),

      toggleHighContrast: () =>
        set((state) => ({
          // @ts-ignore - extend type to support high_contrast dynamically
          ui_preferences: {
            ...state.ui_preferences,
            high_contrast: !(state.ui_preferences as any).high_contrast,
          },
        })),

      toggleSound: () =>
        set((state) => ({
          ui_preferences: {
            ...state.ui_preferences,
            sound_enabled: !state.ui_preferences.sound_enabled,
          },
        })),
    }),
    {
      name: 'gift-genie-store-v2',
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        search_history: state.search_history,
        ui_preferences: state.ui_preferences,
        tutorial_completed: state.tutorial_completed,
        premium_features_unlocked: state.premium_features_unlocked,
      }),
    }
  )
);

// Expose store for lightweight access
if (typeof window !== 'undefined') {
  try {
    (window as any).giftGenieStore = { getState: useAppStore.getState };
  } catch {}
}

