import { useState, useRef, useEffect } from 'react';
import { useAppStore } from '../stores/appStore';
import { orchestratorEngine } from '../services/orchestratorEngine';
import { Send, Loader2 } from 'lucide-react';

interface ChatInputProps {
  onExecutionStart: (executionId: string) => void;
}

export function ChatInput({ onExecutionStart }: ChatInputProps) {
  const [input, setInput] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const {
    selectedOrchestratorModel,
    setSelectedOrchestratorModel,
    forcedAgent,
    modelsConfig,
    isBrainstorming,
    setIsBrainstorming,
    setExecutionPlan,
    addMessage,
  } = useAppStore();

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = textareaRef.current.scrollHeight + 'px';
    }
  }, [input]);

  const handleSubmit = async () => {
    if (!input.trim() || isBrainstorming) return;

    const userMessage = input.trim();
    setInput('');

    // Add user message
    addMessage({
      id: Date.now().toString(),
      role: 'user',
      content: userMessage,
      timestamp: new Date(),
      orchestrator_model: selectedOrchestratorModel,
    });

    // Start brainstorming
    setIsBrainstorming(true);

    try {
      // Gather context (simplified for now)
      const context = {
        current_file: 'App.jsx', // TODO: Get from IDE state
        workspace: '/project', // TODO: Get from IDE state
      };

      // Analyze intent
      const plan = await orchestratorEngine.analyzeIntent(
        userMessage,
        selectedOrchestratorModel,
        context
      );

      // If agent was forced, override the plan
      if (forcedAgent) {
        plan.agent = forcedAgent;
        plan.steps = [`Using forced agent: ${forcedAgent}`, ...plan.steps];
      }

      setExecutionPlan(plan);

      // Add orchestrator message
      addMessage({
        id: Date.now().toString(),
        role: 'orchestrator',
        content: formatExecutionPlan(plan),
        timestamp: new Date(),
        agent_selected: plan.agent,
        orchestrator_model: selectedOrchestratorModel,
      });
    } catch (error) {
      console.error('Brainstorm error:', error);
      addMessage({
        id: Date.now().toString(),
        role: 'system',
        content: `Error analyzing request: ${error instanceof Error ? error.message : 'Unknown error'}`,
        timestamp: new Date(),
      });
      setIsBrainstorming(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  // Get available orchestrator models
  const orchestratorModels = modelsConfig
    ? [
        modelsConfig.ops_analytics?.tier1_primary.model,
        modelsConfig.heavy_reasoning?.tier1_primary.model,
      ].filter(Boolean)
    : [];

  return (
    <div className="space-y-3">
      {/* Model Selection */}
      <div className="flex gap-3">
        <div className="flex-1">
          <label className="text-xs text-sovereign-text-dim mb-1 block">
            Orchestrator Model
          </label>
          <select
            value={selectedOrchestratorModel}
            onChange={(e) => setSelectedOrchestratorModel(e.target.value)}
            className="input-field w-full text-sm"
            disabled={isBrainstorming}
          >
            {orchestratorModels.map((model) => (
              <option key={model} value={model}>
                {model?.split('/').pop()?.split(':')[0]}
              </option>
            ))}
          </select>
        </div>

        {forcedAgent && (
          <div className="flex-1">
            <label className="text-xs text-sovereign-text-dim mb-1 block">
              Forced Agent
            </label>
            <div className="input-field bg-sovereign-cyan/10 border-sovereign-cyan text-sm flex items-center">
              ðŸŽ¯ {forcedAgent.replace(/_/g, ' ')}
            </div>
          </div>
        )}
      </div>

      {/* Input */}
      <div className="flex gap-3">
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={
            forcedAgent
              ? `Using ${forcedAgent}... Type your request...`
              : 'Type your request...'
          }
          className="input-field flex-1 resize-none min-h-[60px] max-h-[200px]"
          disabled={isBrainstorming}
          rows={1}
        />

        <button
          onClick={handleSubmit}
          disabled={!input.trim() || isBrainstorming}
          className="btn-primary px-6 self-end disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isBrainstorming ? (
            <Loader2 className="w-5 h-5 animate-spin" />
          ) : (
            <Send className="w-5 h-5" />
          )}
        </button>
      </div>

      <div className="text-xs text-sovereign-text-dim">
        Press Enter to send â€¢ Shift+Enter for new line
      </div>
    </div>
  );
}

function formatExecutionPlan(plan: any): string {
  return `ðŸ’­ Orchestrator Analysis:

Intent: ${plan.intent}
Category: ${plan.category}
Selected Agent: ${plan.agent}
Model: ${plan.model.split('/').pop()}

Execution Plan:
${plan.steps.map((step: string, i: number) => `${i + 1}. ${step}`).join('\n')}

â±ï¸ Estimated time: ${plan.estimated_time}
ðŸ“ Files to modify: ${plan.files_to_modify.length > 0 ? plan.files_to_modify.join(', ') : 'None'}
ðŸŽ¯ Confidence: ${(plan.confidence * 100).toFixed(0)}%

Does this look good? (Type "proceed" to continue, or suggest changes)`;
}
