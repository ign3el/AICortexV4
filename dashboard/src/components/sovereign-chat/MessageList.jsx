import { User, Bot, Brain, FastForward } from 'lucide-react';
import { ThoughtBlock } from './ThoughtBlock';

export function MessageList({ messages, onPromote }) {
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
                    <div className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 ${message.role === 'user'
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
                                {new Date(message.timestamp).toLocaleTimeString()}
                            </span>
                        </div>

                        <div className="text-sm whitespace-pre-wrap text-white">
                            {message.thoughts && message.thoughts.length > 0 && (
                                <ThoughtBlock thoughts={message.thoughts} />
                            )}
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
                                        ⏱️ {message.duration.toFixed(1)}s
                                    </span>
                                )}
                                {message.tokens_used && (
                                    <span className="bg-sovereign-panel-light px-2 py-1 rounded">
                                        🎯 {message.tokens_used} tokens
                                    </span>
                                )}
                                {message.files_modified && message.files_modified.length > 0 && (
                                    <span className="bg-sovereign-panel-light px-2 py-1 rounded">
                                        📝 {message.files_modified.length} files
                                    </span>
                                )}

                                {onPromote && (
                                    <button
                                        onClick={() => onPromote(message.content)}
                                        className="bg-sovereign-cyan/10 border border-sovereign-cyan/30 text-sovereign-cyan px-2 py-0.5 rounded hover:bg-sovereign-cyan/30 transition-all flex items-center gap-1 ml-auto border-[#00f3ff]/30 text-[#00f3ff]"
                                    >
                                        <FastForward className="w-3 h-3" />
                                        Promote to Kernel
                                    </button>
                                )}
                            </div>
                        )}
                    </div>
                </div>
            ))}
        </div>
    );
}
