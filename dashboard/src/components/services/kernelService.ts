// Service for communicating with AI Cortex Kernel (Port 8888)

import type { ModelsConfig, Agent, AgentRequest } from '../types';

const KERNEL_BASE_URL = 'http://localhost:8888';

export class KernelService {
  private static instance: KernelService;

  private constructor() { }

  static getInstance(): KernelService {
    if (!KernelService.instance) {
      KernelService.instance = new KernelService();
    }
    return KernelService.instance;
  }

  /**
   * Check kernel health
   */
  async checkHealth(): Promise<{ status: string; online: boolean }> {
    try {
      const response = await fetch(`${KERNEL_BASE_URL}/health`, {
        signal: AbortSignal.timeout(3000),
      });

      if (response.ok) {
        return { status: 'online', online: true };
      }
      return { status: 'error', online: false };
    } catch (error) {
      return { status: 'offline', online: false };
    }
  }

  /**
   * Load models.json from kernel
   */
  async getModelsConfig(): Promise<ModelsConfig> {
    const response = await fetch(`${KERNEL_BASE_URL}/api/config/models`);
    if (!response.ok) {
      throw new Error('Failed to load models config');
    }
    return response.json();
  }

  /**
   * Get list of all agents
   */
  async getAgents(): Promise<Agent[]> {
    const response = await fetch(`${KERNEL_BASE_URL}/api/agents`);
    if (!response.ok) {
      throw new Error('Failed to load agents');
    }
    return response.json();
  }

  /**
   * Get agent metrics
   */
  async getAgentMetrics(agentName: string): Promise<any> {
    const response = await fetch(`${KERNEL_BASE_URL}/api/agents/${agentName}/metrics`);
    if (!response.ok) {
      throw new Error(`Failed to load metrics for ${agentName}`);
    }
    return response.json();
  }

  /**
   * Get agent execution history
   */
  async getAgentHistory(agentName: string): Promise<any> {
    const response = await fetch(`${KERNEL_BASE_URL}/api/agents/${agentName}/history`);
    if (!response.ok) {
      throw new Error(`Failed to load history for ${agentName}`);
    }
    return response.json();
  }

  /**
   * Get brain content (for learning)
   */
  async getBrainContent(): Promise<any> {
    const response = await fetch(`${KERNEL_BASE_URL}/api/brain/content`);
    if (!response.ok) {
      throw new Error('Failed to load brain content');
    }
    return response.json();
  }

  /**
   * Execute agent
   */
  async runAgent(request: AgentRequest): Promise<{ execution_id: string }> {
    const response = await fetch(`${KERNEL_BASE_URL}/run/agent`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      throw new Error('Failed to execute agent');
    }

    return response.json();
  }

  /**
   * Create SSE connection for streaming updates
   */
  createStreamConnection(executionId: string): EventSource {
    return new EventSource(`${KERNEL_BASE_URL}/stream?execution_id=${executionId}`);
  }

  /**
   * Create direct AI stream (brainstorm)
   */
  getAIStream(prompt: string, model?: string, sessionId?: string, target: 'chat-only' | 'kernel' = 'chat-only'): EventSource {
    const encodedPrompt = encodeURIComponent(prompt);
    const params = new URLSearchParams({
      prompt: prompt,
      target: target,
    });
    if (model) params.append('model', model);
    if (sessionId) params.append('session_id', sessionId);

    return new EventSource(`${KERNEL_BASE_URL}/api/ai/stream?${params.toString()}`);
  }

  /**
   * Get execution history
   */
  async getExecutionHistory(executionId: string): Promise<any> {
    const response = await fetch(`${KERNEL_BASE_URL}/run/history/${executionId}`);
    if (!response.ok) {
      throw new Error('Failed to load execution history');
    }
    return response.json();
  }
}

export const kernelService = KernelService.getInstance();
