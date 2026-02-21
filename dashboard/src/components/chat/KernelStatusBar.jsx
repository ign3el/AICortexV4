import React from 'react';
import { Activity, Zap, Shield, Wifi, RefreshCw } from 'lucide-react';
import { useChatStore, chatStore } from '../../lib/sovereign/store';
import { storage } from '../../lib/sovereign/storage';

export const KernelStatusBar = () => {
    const { phase, showHistory } = useChatStore();

    const handleClear = (e) => {
        e.stopPropagation();
        // V4.9: Auto-Save is active. Reset simply starts a fresh session ID.
        chatStore.reset();
    };

    return (
        <div className="h-14 flex items-center justify-between px-6 border-b border-white/10 bg-white/5 shrink-0 z-20">
            <div className="flex items-center gap-3">
                <div className={`w-2.5 h-2.5 rounded-full shadow-[0_0_15px_currentColor] transition-colors duration-500
                    ${phase === 'IDLE' ? 'bg-white/20' :
                        phase === 'READY' ? 'bg-[var(--color-primary)]' :
                            phase === 'EXECUTING' || phase === 'STREAMING' ? 'bg-[var(--color-primary)] animate-pulse' :
                                'bg-emerald-500'}`}
                />
                <div className="flex flex-col">
                    <span className="text-[10px] font-black uppercase tracking-[0.25em] text-white leading-none">
                        Command Deck
                    </span>
                    <span className="text-[8px] uppercase text-text-dim opacity-60 font-mono mt-1 tracking-widest flex items-center gap-2">
                        STATUS: <span className="text-[var(--color-primary)]">{phase}</span>
                    </span>
                </div>
            </div>

            <div className="flex gap-4 opacity-100 items-center">
                <button
                    onClick={handleClear}
                    className="flex items-center gap-1.5 px-2 py-1 rounded hover:bg-white/10 transition-colors text-white/50 hover:text-white" title="Reset Session"
                >
                    <RefreshCw className="w-3 h-3" />
                    <span className="text-[8px] font-mono uppercase">New</span>
                </button>

                {/* History Button (Scaffold) */}
                <button
                    onClick={() => chatStore.toggleHistory()}
                    className={`flex items-center gap-1.5 px-2 py-1 rounded transition-colors ${showHistory ? 'bg-white/20 text-white' : 'hover:bg-white/10 text-white/50 hover:text-white'}`}
                    title="View History"
                >
                    <Activity className="w-3 h-3" />
                    <span className="text-[8px] font-mono uppercase">History</span>
                </button>

                <div className="h-3 w-px bg-white/20" />

                <div className="flex items-center gap-1.5" title="Kernel Link">
                    <Wifi className="w-3 h-3 text-emerald-500" />
                    <span className="text-[8px] font-mono">ONLINE</span>
                </div>
            </div>
        </div>
    );
};
