import React, { useEffect, useState, useRef } from 'react';
import { useChatStore, chatStore } from '../../lib/sovereign/store';
import { Terminal, Shield, CheckCircle, Activity, Play } from 'lucide-react';
import { Badge } from '../UIComponents';

export const StreamView = () => {
    // Phase Conductor State
    const { phase, executionPlan, lastLog } = useChatStore();
    const [logs, setLogs] = useState([]);
    const [progress, setProgress] = useState(0);
    const bottomRef = useRef(null);

    // Auto-scroll
    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [logs]);

    // LAW 3: Kernel Execution & Streaming (Real Wiring via Store)
    useEffect(() => {
        if (lastLog) {
            // Append log from global bus
            setLogs(prev => [...prev, {
                type: lastLog.type || 'INFO',
                content: typeof lastLog.message === 'string' ? lastLog.message : (lastLog.content || JSON.stringify(lastLog)),
                timestamp: new Date().toISOString()
            }]);

            // Heuristic Progress
            setProgress(prev => Math.min(prev + 2, 98));

            // Check for Completion Signal
            if (lastLog.type === 'COMPLETE' || lastLog.status === 'success' || (lastLog.message && lastLog.message.includes("Executive Order Completed"))) {
                setProgress(100);
                chatStore.setPhase("COMPLETED");
                chatStore.addMessage({
                    id: Date.now().toString(),
                    role: 'assistant',
                    content: "Execution completed successfully. Artifacts updated.",
                    metadata: { agent: "Kernel" }
                });
            }
        }
    }, [lastLog]);

    return (
        <div className="h-full flex flex-col font-mono text-xs bg-black/95 text-green-500/80 p-4 border-l border-green-500/20 shadow-[inset_0_0_50px_rgba(0,0,0,0.8)]">
            <div className="flex justify-between items-center mb-4 border-b border-green-500/20 pb-2">
                <div className="flex items-center gap-2">
                    <Activity className="w-4 h-4 animate-pulse text-green-400" />
                    <span className="uppercase font-bold tracking-widest text-green-400 text-[10px]">Kernel Uplink Active</span>
                </div>
                <div className="flex items-center gap-4">
                    <span className="text-[10px] opacity-60">PID: {Math.floor(Math.random() * 9000) + 1000}</span>
                    <Badge variant="outline" className="border-green-500/30 text-green-400 animate-pulse">LIVE</Badge>
                </div>
            </div>

            <div className="flex-1 overflow-y-auto space-y-1.5 scrollbar-thin scrollbar-thumb-green-900 pr-2">
                {logs.length === 0 && (
                    <div className="opacity-50 italic text-[10px] mt-10 text-center">Waiting for kernel stream...</div>
                )}

                {logs.map((log, i) => (
                    <div key={i} className="flex gap-3 animate-in fade-in duration-300">
                        <span className="opacity-30 select-none shrink-0 text-[10px]">{log.timestamp.split('T')[1].split('.')[0]}</span>
                        <div className="flex-1 break-all">
                            <span className="mr-2 text-green-300 font-bold opacity-80">{`>`}</span>
                            {log.content}
                        </div>
                    </div>
                ))}
                <div ref={bottomRef} />
            </div>

            {/* Progress Bar */}
            <div className="mt-4 h-1 bg-green-900/20 rounded-full overflow-hidden shrink-0">
                <div
                    className="h-full bg-green-500 shadow-[0_0_10px_currentColor] transition-all duration-300 ease-out"
                    style={{ width: `${progress}%` }}
                />
            </div>
        </div>
    );
};
