// Global state management with Zustand for Chat UI
import { create } from 'zustand';

// Initial Preferences
const defaultPreferences = {
    last_orchestrator_model: 'google/gemini-2.0-flash-lite-preview-02-05:free',
    agent_preferences: {},
    global_rules: {
        show_brainstorm: true,
        require_confirmation: true,
        auto_gather_context: true,
        suggest_clarifications: true,
    },
};

export const useChatStore = create((set) => ({
    // Initial state
    kernelStatus: { status: 'offline' },
    modelsConfig: null,
    agents: [],
    messages: [],
    currentExecutionPlan: null,
    selectedOrchestratorModel: 'google/gemini-2.0-flash-lite-preview-02-05:free',
    forcedAgent: null,
    preferences: defaultPreferences,

    isLoading: false,
    isBrainstorming: false,
    isExecuting: false,

    // Actions
    setKernelStatus: (status) => set({ kernelStatus: status }),

    setModelsConfig: (config) => set({ modelsConfig: config }),

    setAgents: (agents) => set({ agents }),

    addMessage: (message) =>
        set((state) => ({
            messages: [...state.messages, message],
        })),

    clearMessages: () => set({ messages: [] }),

    setExecutionPlan: (plan) => set({ currentExecutionPlan: plan }),

    setSelectedOrchestratorModel: (model) =>
        set({ selectedOrchestratorModel: model }),

    setForcedAgent: (agent) => set({ forcedAgent: agent }),

    setPreferences: (preferences) =>
        set((state) => ({
            preferences: { ...state.preferences, ...preferences },
        })),

    setIsLoading: (loading) => set({ isLoading: loading }),

    setIsBrainstorming: (brainstorming) => set({ isBrainstorming: brainstorming }),

    setIsExecuting: (executing) => set({ isExecuting: executing }),
}));
