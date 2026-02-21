// Orchestrator Engine - The AI brain that analyzes user intent and creates execution plans

import { openRouterService } from '../services/openRouterService';
import { kernelService } from '../services/kernelService';
import type { ExecutionPlan, ModelsConfig, OpenRouterMessage } from '../types';

export class OrchestratorEngine {
  private static instance: OrchestratorEngine;
  private modelsConfig: ModelsConfig | null = null;

  private constructor() {}

  static getInstance(): OrchestratorEngine {
    if (!OrchestratorEngine.instance) {
      OrchestratorEngine.instance = new OrchestratorEngine();
    }
    return OrchestratorEngine.instance;
  }

  setModelsConfig(config: ModelsConfig) {
    this.modelsConfig = config;
  }

  /**
   * Analyze user input and create execution plan
   */
  async analyzeIntent(
    userInput: string,
    orchestratorModel: string,
    context?: any
  ): Promise<ExecutionPlan> {
    const systemPrompt = this.buildSystemPrompt();
    const userPrompt = this.buildUserPrompt(userInput, context);

    const messages: OpenRouterMessage[] = [
      { role: 'system', content: systemPrompt },
      { role: 'user', content: userPrompt },
    ];

    try {
      const response = await openRouterService.chat(orchestratorModel, messages, {
        temperature: 0.3,
        max_tokens: 1000,
      });

      const content = response.choices[0]?.message?.content;
      if (!content) {
        throw new Error('No response from orchestrator');
      }

      // Parse the structured response
      return this.parseOrchestratorResponse(content);
    } catch (error) {
      console.error('Orchestrator error:', error);
      // Fallback to simple intent classification
      return this.fallbackIntentClassification(userInput);
    }
  }

  /**
   * Build system prompt for orchestrator
   */
  private buildSystemPrompt(): string {
    const categories = this.modelsConfig
      ? Object.keys(this.modelsConfig).filter(k => k !== 'default')
      : [];

    return `You are the Orchestrator for Sovereign IDE - an AI-powered coding assistant.

Your job is to analyze user requests and create an execution plan by selecting the best agent.

Available Agent Categories:
${categories.map(cat => `- ${cat}: ${this.modelsConfig?.[cat]?.agents.join(', ')}`).join('\n')}

Agent Roles:
- heavy_reasoning: Architect, Research, Optimizer, Debug, Reviewer, Compliance, Risk (Complex analysis)
- hard_coding: Coder (ONLY agent that can modify files), Fixer, Remediator, Integration, FormatChecker
- security_audit: Security, SecurityBasic, DependencyGuard, IntegrityChecker (Security analysis)
- qa_testing: QA, TestValidator, Validator, Performance (Testing and validation)
- ops_analytics: DevOps, Release, Operations, Analytics, Data, Support, UX, Documentation

CRITICAL: Only the "Coder" agent can modify files. All other agents are read-only analysts.

Your Response Format (JSON):
{
  "intent": "bug_fixing|feature_development|architecture_review|security_audit|etc",
  "category": "hard_coding|heavy_reasoning|security_audit|qa_testing|ops_analytics",
  "agent": "specific_agent_name",
  "steps": ["Step 1: ...", "Step 2: ..."],
  "context_needed": ["current_file", "error_logs", "etc"],
  "estimated_time": "15-30 seconds",
  "files_to_modify": ["App.jsx"],
  "confidence": 0.95,
  "reasoning": "Why this agent and plan"
}

Analyze the user's intent deeply and select the most appropriate agent and execution plan.`;
  }

  /**
   * Build user prompt with context
   */
  private buildUserPrompt(userInput: string, context?: any): string {
    let prompt = `User Request: "${userInput}"\n\n`;

    if (context) {
      prompt += `Context:\n`;
      if (context.current_file) prompt += `- Current file: ${context.current_file}\n`;
      if (context.error_message) prompt += `- Error: ${context.error_message}\n`;
      if (context.workspace) prompt += `- Workspace: ${context.workspace}\n`;
    }

    prompt += `\nAnalyze this request and provide the execution plan in JSON format.`;

    return prompt;
  }

  /**
   * Parse orchestrator's JSON response
   */
  private parseOrchestratorResponse(content: string): ExecutionPlan {
    // Try to extract JSON from response (handle markdown code blocks)
    const jsonMatch = content.match(/```json\n([\s\S]*?)\n```/) || 
                     content.match(/\{[\s\S]*\}/);
    
    if (!jsonMatch) {
      throw new Error('Could not parse orchestrator response');
    }

    const jsonStr = jsonMatch[1] || jsonMatch[0];
    const parsed = JSON.parse(jsonStr);

    return {
      intent: parsed.intent || 'general',
      category: parsed.category || 'hard_coding',
      agent: parsed.agent || 'coder',
      model: this.getModelForAgent(parsed.agent, parsed.category),
      steps: parsed.steps || [],
      context: parsed.context_needed || {},
      estimated_time: parsed.estimated_time || '30-60 seconds',
      files_to_modify: parsed.files_to_modify || [],
      confidence: parsed.confidence || 0.8,
    };
  }

  /**
   * Get model for selected agent from models.json
   */
  private getModelForAgent(agent: string, category: string): string {
    if (!this.modelsConfig) return 'unknown';
    
    const categoryConfig = this.modelsConfig[category];
    if (!categoryConfig) return 'unknown';

    return categoryConfig.tier1_primary.model;
  }

  /**
   * Fallback intent classification if AI fails
   */
  private fallbackIntentClassification(userInput: string): ExecutionPlan {
    const lower = userInput.toLowerCase();

    // Simple keyword matching
    if (lower.includes('fix') || lower.includes('bug') || lower.includes('error')) {
      return {
        intent: 'bug_fixing',
        category: 'hard_coding',
        agent: 'debug',
        model: 'meta-llama/llama-3.3-70b-instruct:free',
        steps: ['Analyze error', 'Identify fix', 'Handoff to Coder'],
        context: {},
        estimated_time: '15-30 seconds',
        files_to_modify: [],
        confidence: 0.7,
      };
    }

    if (lower.includes('create') || lower.includes('build') || lower.includes('add')) {
      return {
        intent: 'feature_development',
        category: 'hard_coding',
        agent: 'coder',
        model: 'meta-llama/llama-3.3-70b-instruct:free',
        steps: ['Understand requirements', 'Generate code', 'Write files'],
        context: {},
        estimated_time: '30-60 seconds',
        files_to_modify: [],
        confidence: 0.7,
      };
    }

    if (lower.includes('review') || lower.includes('analyze') || lower.includes('check')) {
      return {
        intent: 'code_review',
        category: 'heavy_reasoning',
        agent: 'reviewer',
        model: 'meta-llama/llama-3.3-70b-instruct:free',
        steps: ['Review code', 'Identify issues', 'Provide recommendations'],
        context: {},
        estimated_time: '20-40 seconds',
        files_to_modify: [],
        confidence: 0.7,
      };
    }

    // Default to coder
    return {
      intent: 'general',
      category: 'hard_coding',
      agent: 'coder',
      model: 'meta-llama/llama-3.3-70b-instruct:free',
      steps: ['Process request', 'Execute task'],
      context: {},
      estimated_time: '30-60 seconds',
      files_to_modify: [],
      confidence: 0.6,
    };
  }

  /**
   * Refine execution plan based on user feedback
   */
  async refinePlan(
    originalPlan: ExecutionPlan,
    userFeedback: string,
    orchestratorModel: string
  ): Promise<ExecutionPlan> {
    const messages: OpenRouterMessage[] = [
      {
        role: 'system',
        content: 'You are refining an execution plan based on user feedback. Return updated JSON.',
      },
      {
        role: 'user',
        content: `Original Plan: ${JSON.stringify(originalPlan, null, 2)}\n\nUser Feedback: "${userFeedback}"\n\nProvide updated plan in JSON format.`,
      },
    ];

    const response = await openRouterService.chat(orchestratorModel, messages);
    const content = response.choices[0]?.message?.content;

    if (!content) {
      return originalPlan; // Return original if refinement fails
    }

    return this.parseOrchestratorResponse(content);
  }
}

export const orchestratorEngine = OrchestratorEngine.getInstance();
