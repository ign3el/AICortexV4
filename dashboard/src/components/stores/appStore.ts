// Global state management for Full Sovereign IDE

import { create } from 'zustand';
import type {
  ModelsConfig,
  Agent,
  ChatMessage,
  ChatSession,
  KernelStatus,
  ExecutionPlan,
  UserPreferences,
  FileNode,
  EditorTab,
  WorkspaceInfo
} from '../types';

interface AppState {
  // Kernel connection
  kernelStatus: KernelStatus;
  setKernelStatus: (status: KernelStatus) => void;

  sessionId: string;
  setSessionId: (id: string) => void;

  // Configuration
  modelsConfig: ModelsConfig | null;
  agents: Agent[];
  setModelsConfig: (config: ModelsConfig) => void;
  setAgents: (agents: Agent[]) => void;

  // Chat
  messages: ChatMessage[];
  sessions: ChatSession[];
  addMessage: (message: ChatMessage) => void;
  clearMessages: () => void;
  createNewSession: () => void;
  loadSession: (sessionId: string) => void;

  // Orchestrator
  currentExecutionPlan: ExecutionPlan | null;
  setExecutionPlan: (plan: ExecutionPlan | null) => void;

  selectedOrchestratorModel: string;
  setSelectedOrchestratorModel: (model: string) => void;

  forcedAgent: string | null;
  setForcedAgent: (agent: string | null) => void;

  // Workspace & Files
  workspace: WorkspaceInfo | null;
  setWorkspace: (workspace: WorkspaceInfo | null) => void;

  fileTree: FileNode[];
  setFileTree: (tree: FileNode[]) => void;

  // Editor
  openTabs: EditorTab[];
  activeTabId: string | null;

  openFile: (filepath: string, content: string) => void;
  closeTab: (tabId: string) => void;
  setActiveTab: (tabId: string) => void;
  updateTabContent: (tabId: string, content: string) => void;
  markTabDirty: (tabId: string, isDirty: boolean) => void;

  // User preferences
  preferences: UserPreferences;
  setPreferences: (preferences: Partial<UserPreferences>) => void;

  // UI state
  isLoading: boolean;
  setIsLoading: (loading: boolean) => void;

  isBrainstorming: boolean;
  setIsBrainstorming: (brainstorming: boolean) => void;

  isExecuting: boolean;
  setIsExecuting: (executing: boolean) => void;

  isAwaitingConfirmation: boolean;
  setIsAwaitingConfirmation: (awaiting: boolean) => void;

  // Layout
  leftPaneWidth: number;
  rightPaneWidth: number;
  setLeftPaneWidth: (width: number) => void;
  setRightPaneWidth: (width: number) => void;
}

export const useAppStore = create<AppState>((set, get) => ({
  // Initial state
  kernelStatus: { status: 'offline' },
  sessionId: crypto.randomUUID(),
  modelsConfig: null,
  agents: [],
  messages: [],
  sessions: [],
  currentExecutionPlan: null,
  selectedOrchestratorModel: 'google/gemini-2.0-flash-lite-preview-02-05:free',
  forcedAgent: null,
  workspace: null,
  fileTree: [],
  openTabs: [],
  activeTabId: null,
  preferences: {
    last_orchestrator_model: 'google/gemini-2.0-flash-lite-preview-02-05:free',
    agent_preferences: {},
    global_rules: {
      show_brainstorm: true,
      require_confirmation: true,
      auto_gather_context: true,
      suggest_clarifications: true,
    },
  },
  isLoading: false,
  isBrainstorming: false,
  isExecuting: false,
  isAwaitingConfirmation: false,
  leftPaneWidth: 250,
  rightPaneWidth: 550,

  // Actions
  setKernelStatus: (status) => set({ kernelStatus: status }),

  setSessionId: (id) => set({ sessionId: id }),

  setModelsConfig: (config) => set({ modelsConfig: config }),

  setAgents: (agents) => set({ agents }),

  addMessage: (message) =>
    set((state) => {
      const newMessages = [...state.messages, message];

      // Update or create session in history
      const sessionIndex = state.sessions.findIndex(s => s.id === state.sessionId);
      let newSessions = [...state.sessions];

      if (sessionIndex >= 0) {
        newSessions[sessionIndex] = {
          ...newSessions[sessionIndex],
          messages: newMessages,
          timestamp: new Date()
        };
      } else {
        newSessions.push({
          id: state.sessionId,
          timestamp: new Date(),
          messages: newMessages,
          workspace: state.workspace?.name || 'default',
          total_tokens: 0,
          total_duration: 0
        });
      }

      return {
        messages: newMessages,
        sessions: newSessions
      };
    }),

  clearMessages: () => set({ messages: [] }),

  createNewSession: () => {
    const newId = crypto.randomUUID();
    set((state) => ({
      sessionId: newId,
      messages: [],
      isAwaitingConfirmation: false,
      isExecuting: false,
      currentExecutionPlan: null
    }));
  },

  loadSession: (sessionId) => {
    set((state) => {
      const session = state.sessions.find(s => s.id === sessionId);
      if (!session) return state;
      return {
        sessionId: session.id,
        messages: session.messages
      };
    });
  },

  setExecutionPlan: (plan) => set({ currentExecutionPlan: plan }),

  setSelectedOrchestratorModel: (model) =>
    set({ selectedOrchestratorModel: model }),

  setForcedAgent: (agent) => set({ forcedAgent: agent }),

  setWorkspace: (workspace) => set({ workspace }),

  setFileTree: (tree) => set({ fileTree: tree }),

  // Editor tab management
  openFile: (filepath, content) => {
    const state = get();
    const existingTab = state.openTabs.find(tab => tab.filepath === filepath);

    if (existingTab) {
      // Tab already open, just activate it
      set({ activeTabId: existingTab.id });
    } else {
      // Create new tab
      const filename = filepath.split('/').pop() || filepath;
      const language = getLanguageFromFilename(filename);

      const newTab: EditorTab = {
        id: crypto.randomUUID(),
        filename,
        filepath,
        content,
        language,
        isDirty: false,
      };

      set({
        openTabs: [...state.openTabs, newTab],
        activeTabId: newTab.id,
      });
    }
  },

  closeTab: (tabId) => {
    const state = get();
    const newTabs = state.openTabs.filter(tab => tab.id !== tabId);
    let newActiveTabId = state.activeTabId;

    if (state.activeTabId === tabId) {
      // Find next tab to activate
      const closedIndex = state.openTabs.findIndex(tab => tab.id === tabId);
      if (newTabs.length > 0) {
        const nextIndex = Math.min(closedIndex, newTabs.length - 1);
        newActiveTabId = newTabs[nextIndex].id;
      } else {
        newActiveTabId = null;
      }
    }

    set({
      openTabs: newTabs,
      activeTabId: newActiveTabId,
    });
  },

  setActiveTab: (tabId) => set({ activeTabId: tabId }),

  updateTabContent: (tabId, content) => {
    const state = get();
    const newTabs = state.openTabs.map(tab =>
      tab.id === tabId ? { ...tab, content } : tab
    );
    set({ openTabs: newTabs });
  },

  markTabDirty: (tabId, isDirty) => {
    const state = get();
    const newTabs = state.openTabs.map(tab =>
      tab.id === tabId ? { ...tab, isDirty } : tab
    );
    set({ openTabs: newTabs });
  },

  setPreferences: (preferences) =>
    set((state) => ({
      preferences: { ...state.preferences, ...preferences },
    })),

  setIsLoading: (loading) => set({ isLoading: loading }),

  setIsBrainstorming: (brainstorming) => set({ isBrainstorming: brainstorming }),

  setIsExecuting: (executing) => set({ isExecuting: executing }),

  setIsAwaitingConfirmation: (awaiting) => set({ isAwaitingConfirmation: awaiting }),

  setLeftPaneWidth: (width) => set({ leftPaneWidth: width }),

  setRightPaneWidth: (width) => set({ rightPaneWidth: width }),
}));

export const useChatStore = useAppStore;
export const useIDEStore = useAppStore;

// Helper function to determine language from filename
function getLanguageFromFilename(filename: string): string {
  const ext = filename.split('.').pop()?.toLowerCase();
  const languageMap: Record<string, string> = {
    'js': 'javascript',
    'jsx': 'javascript',
    'ts': 'typescript',
    'tsx': 'typescript',
    'py': 'python',
    'json': 'json',
    'html': 'html',
    'css': 'css',
    'scss': 'scss',
    'md': 'markdown',
    'txt': 'plaintext',
    'yml': 'yaml',
    'yaml': 'yaml',
    'xml': 'xml',
    'sql': 'sql',
    'sh': 'shell',
    'bash': 'shell',
  };

  return languageMap[ext || ''] || 'plaintext';
}
