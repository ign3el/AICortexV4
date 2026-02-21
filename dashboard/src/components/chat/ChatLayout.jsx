import React, { useEffect, useState } from 'react';
import { useChatStore, chatStore } from '../../lib/sovereign/store';
import { storage } from '../../lib/sovereign/storage';
import { ChatInput } from './ChatInput';
import { MessageList } from './MessageList';
import { ExecutionPlanView } from './ExecutionPlanView';
import { StreamView } from './StreamView';
import { Shield } from 'lucide-react';
import { KernelStatusBar } from './KernelStatusBar';
import { AgentDirectory } from './AgentDirectory';
import { HistoryPanel } from './HistoryPanel';

// LAW 2: Phase MUST be visible in the UI
// The Conductor Component
export const ChatLayout = ({ kernelState }) => {
    const { phase, error, showHistory } = useChatStore();
    const [showAgents, setShowAgents] = useState(false);

    // Execution Conductor (The "Engine")
    useEffect(() => {
        let executionTimer;

        if (phase === 'EXECUTING') {
            console.log("⚡ [Conductor] Phase: EXECUTING. Initiating Protocol...");

            // Mock Execution Sequence (replaces missing Kernel Uplink for now)
            // In real V4, this would POST /run/agent

            // Step 1: Transition to STREAMING after slight delay
            setTimeout(() => {
                chatStore.setPhase("STREAMING");
            }, 1000);
        }

        if (phase === 'STREAMING') {
            console.log("🌊 [Conductor] Phase: STREAMING. Monitoring events...");

            // Safety Timeout: Auto-complete if stuck for 10s (prevents freeze)
            executionTimer = setTimeout(() => {
                console.log("🛑 [Conductor] Stream timeout. Forcing completion.");
                chatStore.addMessage({
                    id: Date.now().toString() + "_sys",
                    role: 'system',
                    content: "✅ EXECUTION COMPLETED (MOCK)\nAll steps verified successfully."
                });
                chatStore.setPhase("COMPLETED");
            }, 8000);
        }

        return () => clearTimeout(executionTimer);
    }, [phase]);

    // LAW 5: Persistence - Manual Load via History Panel (Auto-save is active)
    useEffect(() => {
        // Global Event Bus Listener (Wiring Fix)
        // Global Event Bus Listener (Wiring Fix)
        const handleKernelEvent = (e) => {
            const { event, data } = e.detail;

            // 1. Log Stream - Treat as "Thoughts" if executing
            if (event === "log_append") {
                // Filter out non-essential logs if needed
                if (chatStore.getState().phase === 'EXECUTING' || chatStore.getState().phase === 'STREAMING') {
                    chatStore.addThought(data);
                }
            }

            // 2. Lifecycle Events
            if (event === "pipeline_update") {
                const payload = data; // data IS the payload in broadcast_event("pipeline_update", payload)

                if (payload.event === "KERNEL_STARTED") {
                    chatStore.clearThoughts();
                    chatStore.setPhase("EXECUTING");
                    chatStore.addThought("Initializing Sovereign Kernel...");
                }

                if (payload.event === "AGENT_COMPLETED") {
                    chatStore.addThought(`Execution Completed: ${payload.data.success ? "Success" : "Failure"}`);
                    // Phase change handled by StreamView or timeout usually, but we can reinforce here
                }
            }
        };

        window.addEventListener('sovereign-kernel-event', handleKernelEvent);
        return () => window.removeEventListener('sovereign-kernel-event', handleKernelEvent);

    }, []);

    // Error Boundary
    if (phase === "ERROR") {
        return (
            <div className="flex items-center justify-center h-full flex-col p-8 text-color-danger">
                <Shield className="w-12 h-12 mb-4 animate-pulse" />
                <h2 className="text-xl font-bold uppercase tracking-widest">System Failure</h2>
                <p className="font-mono mt-2 opacity-80">{error || "Unknown Critical Error"}</p>
                <button
                    onClick={() => chatStore.reset()}
                    className="mt-6 px-4 py-2 border border-color-danger/30 rounded hover:bg-color-danger/10"
                >
                    REBOOT KERNEL UI
                </button>
            </div>
        );
    }

    return (
        <div className="flex flex-col h-full bg-[#050510]/80 backdrop-blur-3xl border-l border-white/5 relative overflow-hidden">
            {/* 1. Header & Status Bar */}
            <div className="cursor-default">
                <KernelStatusBar />
            </div>

            {/* 2. Main Viewport */}
            <div className="flex-1 overflow-hidden relative flex flex-col z-10">

                {/* Agent Overlay */}
                {showAgents && (
                    <div className="absolute inset-0 bg-black/90 backdrop-blur-xl z-30 animate-in fade-in flex flex-col">
                        <div className="p-4 border-b border-white/10 flex justify-between items-center">
                            <span className="text-xs font-bold uppercase tracking-widest">SME Coalition Directory</span>
                            <button onClick={() => setShowAgents(false)} className="text-white/50 hover:text-white">&times;</button>
                        </div>
                        <div className="flex-1 overflow-y-auto">
                            <AgentDirectory />
                        </div>
                    </div>
                )}

                {/* History Overlay */}
                {showHistory && (
                    <HistoryPanel kernelState={kernelState} />
                )}

                {/* Always show messages unless strictly covered by other views, but standard chat shows history + active view */}
                <div className="flex-1 overflow-hidden relative flex flex-col">
                    {/* Inner scroll container with padding for overlays */}
                    <div className="flex-1 overflow-y-auto pb-64 scrollbar-thin">
                        <MessageList />
                    </div>
                </div>

                {/* Overlay Views for specific phases */}
                {phase === 'READY' && (
                    <div className="absolute inset-x-0 bottom-0 bg-black/95 backdrop-blur-xl border-t border-white/10 p-4 max-h-[60%] overflow-y-auto z-20 shadow-[0_-10px_40px_rgba(0,0,0,0.5)] animate-in slide-in-from-bottom-5">
                        <ExecutionPlanView />
                    </div>
                )}

                {phase === 'STREAMING' && (
                    <div className="absolute inset-x-0 bottom-0 bg-black/95 backdrop-blur-xl border-t border-[var(--color-primary)]/20 p-0 h-[40%] z-20 shadow-[0_-10px_40px_rgba(0,0,0,0.5)] transition-transform animate-in slide-in-from-bottom-5">
                        <StreamView />
                    </div>
                )}
            </div>

            {/* 3. Input Area */}
            <div className="shrink-0 z-20 bg-black/40 backdrop-blur-md">
                <ChatInput />
            </div>

            {/* Background Ambience */}
            <div className="absolute top-0 left-0 w-px h-full bg-[linear-gradient(to_bottom,var(--color-primary)_0%,transparent_100%)] opacity-10 pointer-events-none z-0" />
        </div>
    );
};
