import { create } from 'zustand';

const useNeuralLinkStore = create((set, get) => ({
    // Core Stream Data
    events: [],
    isConnected: false,
    isPaused: false,

    // Stats
    fps: 0,
    eventCount: 0,

    // Actions
    addEvent: (event) => set((state) => {
        if (state.isPaused) return state;

        // Keep buffer limited to 500 events to prevent memory leaks
        const newEvents = [event, ...state.events].slice(0, 500);
        return {
            events: newEvents,
            eventCount: state.eventCount + 1
        };
    }),

    setConnectionStatus: (status) => set({ isConnected: status }),
    togglePause: () => set((state) => ({ isPaused: !state.isPaused })),
    clearStream: () => set({ events: [], eventCount: 0 }),

    // Selectors/Computed (if needed)
    getLatestThought: () => {
        const state = get();
        return state.events.find(e => e.type === 'thought') || null;
    }
}));

export default useNeuralLinkStore;
