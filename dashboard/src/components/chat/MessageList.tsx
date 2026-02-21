import type { ChatMessage } from '../types';
import { User, Bot, Brain } from 'lucide-react';

interface MessageListProps {
  messages: ChatMessage[];
}

export function MessageList({ messages }: MessageListProps) {
  if (messages.length === 0) {
    return (
      <div className="flex items-center justify-center h-full text-sovereign-text-dim">
        <div className="text-center">
          <Bot className="w-16 h-16 mx-auto mb-4 text-sovereign-cyan" />
          <h3 className="text-lg font-medium mb-2">Welcome to Sovereign IDE</h3>
          <p className="text-sm">
            Start a conversation with the AI Cortex Kernel
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {messages.map((message) => (
        <div key={message.id} className="flex gap-3">
          {/* Avatar */}
          <div className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 ${
            message.role === 'user'
              ? 'bg-sovereign-panel-light'
              : message.role === 'orchestrator'
              ? 'bg-gradient-cyan-purple'
              : 'bg-sovereign-cyan/20'
          }`}>
            {message.role === 'user' && <User className="w-5 h-5" />}
            {message.role === 'orchestrator' && <Brain className="w-5 h-5" />}
            {message.role === 'assistant' && <Bot className="w-5 h-5 text-sovereign-cyan" />}
          </div>

          {/* Content */}
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-1">
              <span className="font-medium text-sm capitalize">
                {message.role}
              </span>
              {message.orchestrator_model && (
                <span className="text-xs text-sovereign-text-dim">
                  ({message.orchestrator_model.split('/').pop()?.split(':')[0]})
                </span>
              )}
              <span className="text-xs text-sovereign-text-dim">
                {message.timestamp.toLocaleTimeString()}
              </span>
            </div>

            <div className="text-sm whitespace-pre-wrap">
              {message.content}
            </div>

            {/* Metadata */}
            {message.role === 'assistant' && (
              <div className="mt-2 flex flex-wrap gap-2 text-xs text-sovereign-text-dim">
                {message.agent_selected && (
                  <span className="bg-sovereign-panel-light px-2 py-1 rounded">
                    Agent: {message.agent_selected}
                  </span>
                )}
                {message.duration && (
                  <span className="bg-sovereign-panel-light px-2 py-1 rounded">
                    â±ï¸ {message.duration.toFixed(1)}s
                  </span>
                )}
                {message.tokens_used && (
                  <span className="bg-sovereign-panel-light px-2 py-1 rounded">
                    ðŸŽ¯ {message.tokens_used} tokens
                  </span>
                )}
                {message.files_modified && message.files_modified.length > 0 && (
                  <span className="bg-sovereign-panel-light px-2 py-1 rounded">
                    ðŸ“ {message.files_modified.length} files
                  </span>
                )}
              </div>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
