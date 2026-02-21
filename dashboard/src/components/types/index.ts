// Core types for Sovereign IDE Chat UI

export interface ModelsConfig {
  [category: string]: {
    agents: string[];
    tier1_primary: ModelTier;
    tier2_fallback: ModelTier;
    tier3_safety: ModelTier;
  };
}

export interface ModelTier {
  provider: string;
  model: string;
  timeout: number;
}

export interface Agent {
  name: string;
  category: string;
  role: string;
  model: string;
  allowed_tools: string[];
  denied_tools: string[];
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'orchestrator' | 'assistant' | 'system';
  content: string;
  timestamp: Date;
  orchestrator_model?: string;
  agent_selected?: string;
  execution_id?: string;
  context_gathered?: any;
  files_modified?: string[];
  agents_used?: string[];
  tokens_used?: number;
  duration?: number;
  thoughts?: OrchestratorThinking[];
  isStreaming?: boolean;
  isProposal?: boolean;
}

export interface ExecutionPlan {
  intent: string;
  category: string;
  agent: string;
  model: string;
  steps: string[];
  context: any;
  estimated_time: string;
  files_to_modify: string[];
  confidence: number;
}

export interface StreamEvent {
  event: string;
  data: any;
  timestamp: Date;
}

export interface KernelStatus {
  status: 'online' | 'offline' | 'error';
  lastSeen?: Date;
  latency?: number;
}

export interface AgentRequest {
  agent_name: string;
  task: string;
  workflow?: string;
  tools_requested?: string[];
  context: {
    execution_id: string;
    current_file?: string;
    workspace?: string;
    error_message?: string;
    file_content?: string;
    [key: string]: any;
  };
}

export interface OrchestratorThinking {
  step: string;
  content: string;
  timestamp: Date;
}

export interface ChatSession {
  id: string;
  title: string;
  timestamp: Date;
  messages: ChatMessage[];
  workspace: string;
  total_tokens: number;
  total_duration: number;
}

export interface UserPreferences {
  last_orchestrator_model: string;
  agent_preferences: Record<string, string>;
  global_rules: {
    show_brainstorm: boolean;
    require_confirmation: boolean;
    auto_gather_context: boolean;
    suggest_clarifications: boolean;
  };
}

// File Explorer Types
export interface FileNode {
  name: string;
  path: string;
  type: 'file' | 'directory';
  children?: FileNode[];
  modified?: Date;
  size?: number;
  gitStatus?: 'M' | 'A' | 'D' | 'U' | '?';
}

export interface EditorTab {
  id: string;
  filename: string;
  filepath: string;
  content: string;
  language: string;
  isDirty: boolean;
  cursorPosition?: { line: number; column: number };
}

export interface WorkspaceInfo {
  path: string;
  name: string;
  files: FileNode[];
  openTabs: EditorTab[];
  activeTabId?: string;
}
