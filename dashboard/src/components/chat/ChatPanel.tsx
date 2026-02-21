import { useState } from 'react';
import { useAppStore } from '../stores/appStore';
import { MessageList } from './MessageList';
import { ChatInput } from './ChatInput';
import { ExecutionPlanView } from './ExecutionPlanView';
import { StreamView } from './StreamView';

export function ChatPanel() {
  const {
    messages,
    currentExecutionPlan,
    isBrainstorming,
    isExecuting,
    kernelStatus,
  } = useAppStore();

  const [executionId, setExecutionId] = useState<string | null>(null);

  if (kernelStatus.status === 'offline') {
    return (
      <div className="glass-panel p-8 h-full flex items-center justify-center">
        <div className="text-center max-w-md">
          <div className="text-6xl mb-4">âš ï¸</div>
          <h2 className="text-2xl font-bold mb-2">Kernel Offline</h2>
          <p className="text-sovereign-text-dim mb-6">
            Cannot connect to AI Cortex Kernel (Port 8888)
          </p>
          
          <div className="space-y-3">
            <button
              onClick={() => window.location.reload()}
              className="btn-primary w-full"
            >
              ðŸ”„ Check Status
            </button>
            
            <div className="text-sm text-sovereign-text-dim">
              <p className="mb-2">To start the service manually:</p>
              <code className="bg-sovereign-panel-light px-2 py-1 rounded">
                services.msc â†’ CortexV4Kernel â†’ Start
              </code>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="glass-panel h-full flex flex-col">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4">
        <MessageList messages={messages} />
        
        {/* Brainstorm/Execution View */}
        {isBrainstorming && currentExecutionPlan && (
          <ExecutionPlanView plan={currentExecutionPlan} />
        )}
        
        {isExecuting && executionId && (
          <StreamView executionId={executionId} />
        )}
      </div>

      {/* Input */}
      <div className="border-t border-sovereign-border p-4">
        <ChatInput onExecutionStart={(id) => setExecutionId(id)} />
      </div>
    </div>
  );
}
