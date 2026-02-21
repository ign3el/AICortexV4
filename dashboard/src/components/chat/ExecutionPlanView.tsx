import { useAppStore } from '../stores/appStore';
import { kernelService } from '../services/kernelService';
import type { ExecutionPlan } from '../types';
import { CheckCircle, XCircle, Edit } from 'lucide-react';

interface ExecutionPlanViewProps {
  plan: ExecutionPlan;
}

export function ExecutionPlanView({ plan }: ExecutionPlanViewProps) {
  const {
    setIsBrainstorming,
    setIsExecuting,
    setExecutionPlan,
    addMessage,
  } = useAppStore();

  const handleProceed = async () => {
    setIsBrainstorming(false);
    setIsExecuting(true);

    const executionId = crypto.randomUUID();

    try {
      // Call kernel
      await kernelService.runAgent({
        agent_name: plan.agent,
        task: plan.intent,
        context: {
          execution_id: executionId,
          ...plan.context,
        },
      });

      // Success message will be added by StreamView
    } catch (error) {
      addMessage({
        id: Date.now().toString(),
        role: 'system',
        content: `Execution error: ${error instanceof Error ? error.message : 'Unknown error'}`,
        timestamp: new Date(),
      });
      setIsExecuting(false);
    }

    setExecutionPlan(null);
  };

  const handleCancel = () => {
    setIsBrainstorming(false);
    setExecutionPlan(null);
    
    addMessage({
      id: Date.now().toString(),
      role: 'system',
      content: 'Execution cancelled.',
      timestamp: new Date(),
    });
  };

  return (
    <div className="mt-4 glass-panel p-4 border-2 border-sovereign-cyan">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-bold text-sovereign-cyan">
          ðŸ“‹ Execution Plan Ready
        </h3>
        <div className="text-sm text-sovereign-text-dim">
          Confidence: {(plan.confidence * 100).toFixed(0)}%
        </div>
      </div>

      <div className="space-y-3 mb-4">
        <div className="grid grid-cols-2 gap-3 text-sm">
          <div>
            <span className="text-sovereign-text-dim">Intent:</span>{' '}
            <span className="font-medium">{plan.intent}</span>
          </div>
          <div>
            <span className="text-sovereign-text-dim">Category:</span>{' '}
            <span className="font-medium">{plan.category}</span>
          </div>
          <div>
            <span className="text-sovereign-text-dim">Agent:</span>{' '}
            <span className="font-medium capitalize">{plan.agent}</span>
          </div>
          <div>
            <span className="text-sovereign-text-dim">Model:</span>{' '}
            <span className="font-medium">{plan.model.split('/').pop()?.split(':')[0]}</span>
          </div>
        </div>

        <div>
          <div className="text-sm text-sovereign-text-dim mb-2">Steps:</div>
          <ol className="text-sm space-y-1 list-decimal list-inside">
            {plan.steps.map((step, i) => (
              <li key={i}>{step}</li>
            ))}
          </ol>
        </div>

        <div className="flex gap-4 text-sm">
          <div>
            <span className="text-sovereign-text-dim">â±ï¸ Time:</span>{' '}
            {plan.estimated_time}
          </div>
          <div>
            <span className="text-sovereign-text-dim">ðŸ“ Files:</span>{' '}
            {plan.files_to_modify.length > 0
              ? plan.files_to_modify.join(', ')
              : 'None'}
          </div>
        </div>
      </div>

      <div className="flex gap-3">
        <button
          onClick={handleProceed}
          className="btn-primary flex-1 flex items-center justify-center gap-2"
        >
          <CheckCircle className="w-5 h-5" />
          Proceed
        </button>

        <button
          onClick={handleCancel}
          className="btn-secondary px-6 flex items-center gap-2"
        >
          <XCircle className="w-5 h-5" />
          Cancel
        </button>
      </div>

      <div className="mt-3 text-xs text-sovereign-text-dim text-center">
        Or type suggestions to refine the plan
      </div>
    </div>
  );
}
