import React from 'react';
import { useChatStore, chatStore } from '../../lib/sovereign/store';
import { Play, Clock, AlertTriangle, FileCode } from 'lucide-react';
import { Badge } from '../UIComponents';

export const ExecutionPlanView = () => {
    const { executionPlan } = useChatStore();

    if (!executionPlan) return null;

    const handleProceed = () => {
        // LAW 1: Explicit Execution Trigger
        chatStore.setPhase("EXECUTING");
    };

    return (
        <div className="space-y-4">
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full bg-[var(--color-accent)] animate-pulse" />
                    <span className="text-xs font-bold uppercase tracking-widest text-[var(--color-accent)]">Execution Ready</span>
                </div>
                <Badge variant="outline" className="font-mono">{executionPlan.estimates.time}</Badge>
            </div>

            <div className="space-y-2">
                {executionPlan.steps.map((step, i) => (
                    <div key={step.id} className="bg-white/5 border border-white/5 rounded p-3 flex gap-3">
                        <div className="text-[var(--color-primary)] font-mono font-bold text-xs pt-0.5">{i + 1}.</div>
                        <div className="flex-1">
                            <p className="text-sm text-text-bright">{step.description}</p>
                            {step.files && step.files.length > 0 && (
                                <div className="mt-2 flex flex-wrap gap-2 opacity-60">
                                    {step.files.map(f => (
                                        <div key={f} className="flex items-center gap-1 text-[10px] font-mono bg-black/40 px-2 py-1 rounded">
                                            <FileCode className="w-3 h-3" />
                                            {f}
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>
                    </div>
                ))}
            </div>

            <div className="flex items-center justify-between pt-4 border-t border-white/10">
                <div className="flex items-center gap-2 text-color-warning opacity-80">
                    <AlertTriangle className="w-4 h-4" />
                    <span className="text-[10px] uppercase font-bold tracking-widest">
                        Risk Level: {executionPlan.estimates.risk.toUpperCase()}
                    </span>
                </div>

                <button
                    onClick={handleProceed}
                    className="flex items-center gap-2 bg-[var(--color-primary)] text-black px-6 py-2 rounded font-bold uppercase tracking-widest hover:bg-white transition-colors shadow-[0_0_20px_rgba(0,243,255,0.2)]"
                >
                    <Play className="w-4 h-4 fill-current" />
                    Proceed
                </button>
            </div>
        </div>
    );
};
