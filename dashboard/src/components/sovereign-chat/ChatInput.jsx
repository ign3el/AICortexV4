import React, { useState, useRef, useEffect } from 'react';
import { useChatStore } from '../stores/appStore';
// import { orchestratorEngine } from '../services/orchestratorEngine'; // Removing direct dependency on separate engine for now
import { Send, Loader2 } from 'lucide-react';
import { kernelService } from '../services/kernelService';

export function ChatInput({ onExecutionStart }) {
    const [input, setInput] = useState('');
    const textareaRef = useRef(null);

    const {
        selectedOrchestratorModel,
        setSelectedOrchestratorModel,
        modelsConfig,
        setIsExecuting,
        addMessage,
        isAwaitingConfirmation,
        setIsAwaitingConfirmation
    } = useChatStore();

    // Auto-resize textarea
    useEffect(() => {
        if (textareaRef.current) {
            textareaRef.current.style.height = 'auto';
            textareaRef.current.style.height = textareaRef.current.scrollHeight + 'px';
        }
    }, [input]);

    const handleSubmit = async (overrideInput) => {
        const userMessage = overrideInput || input.trim();
        if (!userMessage) return;

        if (!overrideInput) setInput('');

        // Reset confirmation state
        setIsAwaitingConfirmation(false);

        // Add user message to UI
        addMessage({
            id: Date.now().toString(),
            role: 'user',
            content: userMessage,
            timestamp: new Date(),
        });

        // Trigger the Orchestrator stream (Direct chat/brainstorm/proposal)
        setIsExecuting(true);
        onExecutionStart({ prompt: userMessage });
    };

    const handleProceed = () => {
        setIsAwaitingConfirmation(false);
        // In V5.5, 'Proceed' means sending a "Yes" or specific confirmation token to the orchestrator
        // For now, we'll simulate by triggering the kernel execution directly if promoted
        handleSubmit("Proceed");
    };

    const handleKeyDown = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSubmit();
        }
    };

    // ... Deduplicate models ...
    const orchestratorModels = modelsConfig
        ? [
            modelsConfig.ops_analytics?.tier1_primary.model,
            modelsConfig.heavy_reasoning?.tier1_primary.model,
            'google/gemini-2.0-flash-lite-preview-02-05:free'
        ].filter(Boolean)
        : [];
    const uniqueModels = [...new Set(orchestratorModels)];

    return (
        <div className="space-y-3">
            {isAwaitingConfirmation && (
                <div className="flex gap-2 animate-in slide-in-from-bottom-2 duration-300">
                    <button
                        onClick={handleProceed}
                        className="flex-1 bg-green-500/20 hover:bg-green-500/40 text-green-400 border border-green-500/30 rounded py-2 px-4 transition-all flex items-center justify-center gap-2 font-bold"
                    >
                        âœ… Confirm & Proceed
                    </button>
                    <button
                        onClick={() => setIsAwaitingConfirmation(false)}
                        className="flex-1 bg-white/5 hover:bg-white/10 text-white/60 border border-white/10 rounded py-2 px-4 transition-all flex items-center justify-center gap-2"
                    >
                        âœ ï¸  Revise Plan
                    </button>
                </div>
            )}

            {/* Model Selection */}
            <div className="flex gap-3">
                <div className="flex-1">
                    <label className="text-xs text-white/30 mb-1 block uppercase tracking-widest font-bold">
                        Orchestrator Intelligence
                    </label>
                    <select
                        value={selectedOrchestratorModel}
                        onChange={(e) => setSelectedOrchestratorModel(e.target.value)}
                        className="w-full bg-black/40 border border-white/10 rounded px-3 py-1.5 text-xs text-white/80 focus:border-sovereign-cyan outline-none transition-colors"
                    >
                        {uniqueModels.map((model) => (
                            <option key={model} value={model}>
                                {model?.split('/').pop()?.split(':')[0]}
                            </option>
                        ))}
                    </select>
                </div>
            </div>

            {/* Input Container */}
            <div className="relative group">
                <textarea
                    ref={textareaRef}
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyDown={handleKeyDown}
                    placeholder="Type your request or command..."
                    className="w-full bg-black/60 border border-white/10 rounded-lg p-4 pb-12 text-sm text-white placeholder:text-white/20 focus:border-sovereign-cyan/50 focus:ring-1 focus:ring-sovereign-cyan/20 outline-none transition-all min-h-[100px] resize-none scrollbar-none"
                    rows={1}
                />

                <div className="absolute bottom-2 right-2 left-4 flex justify-between items-center">
                    <div className="text-[10px] text-white/20 font-mono italic">
                        V5.5 Sovereign Intent Engine Active
                    </div>
                    <button
                        onClick={() => handleSubmit()}
                        disabled={!input.trim()}
                        className="bg-sovereign-cyan/20 hover:bg-sovereign-cyan/40 text-sovereign-cyan rounded-md p-2 transition-all disabled:opacity-20"
                    >
                        <Send className="w-4 h-4" />
                    </button>
                </div>
            </div>

            <div className="text-xs text-white/40">
                Press Enter to send • Shift+Enter for new line
            </div>
        </div>
    );
}
