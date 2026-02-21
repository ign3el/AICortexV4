import React, { useState } from 'react';
import { useChatStore } from '../stores/appStore';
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
    } = useChatStore();

    const [executionId, setExecutionId] = useState(null);
    const [streamParams, setStreamParams] = useState(null);

    const handleExecutionStart = (params) => {
        if (typeof params === 'string') {
            setExecutionId(params);
            setStreamParams(null);
        } else {
            setStreamParams(params);
            setExecutionId(null);
        }
    };

    if (kernelStatus.status === 'offline') {
        return (
            <div className="glass-panel p-8 h-full flex items-center justify-center">
                <div className="text-center max-w-md text-white">
                    <div className="text-4xl mb-4 text-yellow-500">⚠</div>
                    <h2 className="text-2xl font-bold mb-2">Kernel Offline</h2>
                    <p className="text-sovereign-text-dim mb-6 text-white/50">
                        Cannot connect to AI Cortex Kernel (Port 8888)
                    </p>

                    <div className="space-y-3">
                        <button
                            onClick={() => window.location.reload()}
                            className="btn-primary w-full bg-sovereign-cyan/20 hover:bg-sovereign-cyan/40 text-sovereign-cyan py-2 rounded"
                        >
                            Refresh Status
                        </button>
                    </div>
                </div>
            </div>
        );
    }

    return (
        <div className="h-full w-full flex flex-col bg-transparent relative z-50 overflow-hidden">
            {/* Messages */}
            <div className="flex-1 overflow-y-auto p-4 text-white bg-transparent custom-scrollbar space-y-4">
                <MessageList
                    messages={messages}
                    onPromote={(text) => {
                        handleExecutionStart({ prompt: text, target: 'kernel' });
                    }}
                />

                {/* Brainstorm/Execution View */}
                {isBrainstorming && currentExecutionPlan && (
                    <ExecutionPlanView plan={currentExecutionPlan} />
                )}

                {isExecuting && (executionId || streamParams) && (
                    <StreamView
                        executionId={executionId}
                        prompt={streamParams?.prompt}
                        target={streamParams?.target}
                    />
                )}
            </div>

            {/* Input */}
            <div className="p-4 bg-black/20 backdrop-blur-md border-t border-white/5">
                <ChatInput onExecutionStart={handleExecutionStart} />
            </div>
        </div>
    );
}
