import React, { useState, useEffect } from 'react';
import { Cpu, Send, Globe, ChevronDown, Check } from 'lucide-react';
import { useChatStore, chatStore } from '../../lib/sovereign/store';
import { Orchestrator } from '../../lib/sovereign/orchestrator';

// Extracted from models.json (Hardcoded for stability as we cannot FS read in browser easily without bridge)
const AVAILABLE_MODELS = [
    { id: "google/gemini-2.0-flash-lite-preview-02-05:free", name: "Gemini 2.0 Flash", provider: "openrouter" },
    { id: "meta-llama/llama-3.3-70b-instruct:free", name: "Llama 3.3 70B", provider: "openrouter" },
    { id: "native_ide_llm", name: "Native Local (Safe)", provider: "native" }
];

export const ChatInput = () => {
    const { phase } = useChatStore();
    const [input, setInput] = useState("");
    const [selectedAgent, setSelectedAgent] = useState("Executive");
    const [selectedModel, setSelectedModel] = useState(AVAILABLE_MODELS[0]);
    const [showModels, setShowModels] = useState(false);

    // LAW 2: Input behavior MUST depend on phase
    const isDisabled = phase === "EXECUTING" || phase === "STREAMING";
    const placeholder = phase === "READY"
        ? "Type 'proceed' to execute or refine plan..."
        : "Command the Sovereign Kernel...";

    const handleSend = async (e) => {
        e.preventDefault();
        if (!input.trim()) return;

        const userInput = input.trim();
        setInput("");

        // Add user message to UI immediately for responsiveness
        chatStore.addMessage({
            id: Date.now().toString(),
            role: 'user',
            content: userInput,
            timestamp: new Date().toISOString()
        });

        // LAW 1 & Phase Logic
        if (phase === "READY") {
            if (userInput.toLowerCase() === "proceed") {
                // EXECUTION PATH
                chatStore.setPhase("EXECUTING");
                return;
            } else {
                // REFINEMENT PATH
                chatStore.setPhase("REFINEMENT");
                // Fallthrough to Orchestrator re-planning
            }
        }

        if (phase === "IDLE" || phase === "COMPLETED" || phase === "ERROR") {
            chatStore.setPhase("BRAINSTORM");
        }

        // Trigger Orchestrator
        try {
            // LAW 2: Must transition via BRAINSTORM to update plan
            chatStore.setPhase("BRAINSTORM");

            const plan = await Orchestrator.plan(userInput, selectedAgent, selectedModel);

            // Add Assistant Message (Atomic update for both modes)
            chatStore.addMessage({
                id: Date.now().toString() + "_response",
                role: 'assistant',
                content: plan.message, // Use Natural Language
                metadata: { agent: plan.agent, intent: plan.intent, model: selectedModel.name }
            });

            // LAW 2: Dual-Mode Branching
            if (plan.intent === "Chat") {
                // CHAT MODE: Skip READY phase. No execution plan needed.
                // Reset to IDLE to allow further chatting.
                // We use a slight delay or just set immediately.
                // Since state transition from BRAINSTORM is allowed to READY or ERROR, 
                // we need to check if BRAINSTORM -> IDLE is allowed. 
                // Wait, store.js likely doesn't allow BRAINSTORM -> IDLE directly?
                // Checked store.js: "BRAINSTORM": ["READY", "REFINEMENT", "ERROR"]. 
                // Missing "IDLE". 
                // We must update Store logic OR transition to READY then IDLE? No that flickers.
                // We will update Store to allow BRAINSTORM -> IDLE (Cancel/Skip).
                // Assuming I will update Store next.
                chatStore.setPhase("IDLE");
            } else {
                // EXECUTION MODE: Task requires approval.
                chatStore.setPlan(plan);
                chatStore.setPhase("READY"); // Transition to READY
            }
        } catch (err) {
            console.error(err);
            chatStore.setError(err.message);
        }
    };

    return (
        <div className="p-4 border-t border-white/10 relative">

            {/* Model Scroller / Dropdown */}
            {showModels && (
                <div className="absolute bottom-full left-4 mb-2 bg-[#0a0a10] border border-white/10 rounded-lg p-2 shadow-2xl z-50 w-64 animate-in fade-in slide-in-from-bottom-2">
                    <div className="text-[10px] uppercase font-bold text-text-dim mb-2 px-2">Select Inference Engine</div>
                    {AVAILABLE_MODELS.map(model => (
                        <div
                            key={model.id}
                            onClick={() => { setSelectedModel(model); setShowModels(false); }}
                            className={`flex items-center justify-between p-2 rounded cursor-pointer hover:bg-white/5 ${selectedModel.id === model.id ? 'text-[var(--color-primary)]' : 'text-text-dim'}`}
                        >
                            <div className="flex flex-col">
                                <span className="text-xs font-medium">{model.name}</span>
                                <span className="text-[9px] opacity-50 uppercase">{model.provider}</span>
                            </div>
                            {selectedModel.id === model.id && <Check className="w-3 h-3" />}
                        </div>
                    ))}
                </div>
            )}

            <form
                onSubmit={handleSend}
                className={`relative flex items-center bg-black/80 rounded-xl border transition-all p-1.5 shadow-2xl
                    ${isDisabled ? 'opacity-50 border-white/5 cursor-not-allowed' : 'border-white/10 focus-within:border-[var(--color-primary)]/40'}
                `}
            >
                {/* Agent Selector (Simplified Visual) */}
                <div className="pl-3 pr-2 border-r border-white/5 mr-2 relative group flex items-center gap-2">
                    <Cpu className="w-4 h-4 text-[var(--color-primary)]" />
                </div>

                <input
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    disabled={isDisabled}
                    placeholder={placeholder}
                    className="flex-1 bg-transparent border-none focus:ring-0 text-[13px] px-2 py-2 text-white placeholder:text-white/20 outline-none font-mono"
                />

                <button
                    type="submit"
                    disabled={isDisabled || !input.trim()}
                    className={`px-4 py-2 rounded-lg transition-all text-[9px] font-black uppercase tracking-widest border
                        ${isDisabled
                            ? 'bg-white/5 text-white/20 border-transparent'
                            : 'bg-[var(--color-primary)]/10 text-[var(--color-primary)] hover:bg-[var(--color-primary)] hover:text-black border-[var(--color-primary)]/20'}
                    `}
                >
                    {phase === "READY" ? "REPLY" : "INIT"}
                </button>
            </form>

            <div className="mt-3 flex justify-between items-center px-2">
                <div
                    onClick={() => setShowModels(!showModels)}
                    className="flex gap-2 text-[9px] uppercase tracking-widest text-text-dim opacity-60 hover:opacity-100 cursor-pointer transition-opacity items-center"
                >
                    <Globe className="w-3 h-3" />
                    <span>Model: <span className="text-white border-b border-dashed border-white/20">{selectedModel.name}</span></span>
                    <ChevronDown className="w-3 h-3" />
                </div>
            </div>
        </div>
    );
};
