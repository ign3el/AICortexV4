import React, { useState, useEffect } from 'react';
import {
    Activity, CheckCircle, Bot, FileJson, Play, RotateCcw,
    Search, Terminal, Shield, ArrowRight, Eye, Code, Zap, Layers
} from 'lucide-react';
import { Card, Badge, Modal } from './UIComponents';
import { ExecutionTimeline } from './ExecutionTimeline';

/**
 * 🎨 Pipeline Master View (V4.3 Sovereign)
 * Deep reflection charcoal glassmorphism.
 * Real-time Think-Streams and Forensic Diffs.
 */
export const PipelineView = ({ state, cognitiveZoom = 'forensic' }) => {
    const activeFlows = (state?.active || []).filter(f => f.mermaid_graph || f.current_step !== "initializing");
    const finishedFlows = (state?.finished || []).filter(f => f.is_workflow || (f.artifact_store && f.artifact_store.length > 1));

    const [selectedRun, setSelectedRun] = useState(null);
    const [selectedStep, setSelectedStep] = useState(null);

    const formatDate = (ts) => {
        if (!ts) return '';
        return new Date(ts).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    };

    const getStatusColor = (status) => {
        const s = (status || "").toLowerCase();
        if (["success", "approved", "completed"].includes(s)) return "success";
        if (["failure", "error", "rejected", "crashed"].includes(s)) return "danger";
        if (["running", "in_progress", "active"].includes(s)) return "primary";
        return "secondary";
    };

    // --- SUB-COMPONENTS ---

    const WorkflowCard = ({ flow, isActive }) => (
        <div
            className={`obsidian-card glass-panel cursor-pointer ${isActive ? 'border-color-primary shadow-[0_0_20px_rgba(0,229,255,0.1)]' : ''}`}
            onClick={() => setSelectedRun(flow)}
        >
            <div className="flex justify-between items-start">
                <div className="flex flex-col gap-1">
                    <div className="flex items-center gap-2">
                        <span className="text-color-primary font-bold text-sm tracking-widest uppercase">
                            {flow.agent || "Mission"}
                        </span>
                        <span className="text-[10px] font-mono opacity-30">#{flow.id.slice(0, 8)}</span>
                    </div>
                    <div className="text-sm font-medium leading-tight line-clamp-2">
                        {flow.task || "Operational objective undefined..."}
                    </div>
                </div>
                <div className={`status-dot !static !animate-none ${isActive ? 'animate-pulse' : ''}`}
                    style={{ background: `var(--color-${getStatusColor(flow.status || (isActive ? 'running' : 'unknown'))})` }}>
                </div>
            </div>

            <div className="flex items-center justify-between mt-auto pt-3 border-t border-white/5">
                <div className="flex items-center gap-3 text-[10px] uppercase font-bold text-text-dim">
                    <span className="flex items-center gap-1">
                        <Activity className="w-3 h-3" />
                        {flow.artifact_store?.length || 0} STEPS
                    </span>
                    <span>{formatDate(flow.timestamp)}</span>
                </div>
                {flow.token_usage && (
                    <div className="text-[10px] font-mono text-color-secondary">
                        {Math.floor(Object.values(flow.token_usage).reduce((a, b) => a + b, 0) / 100) / 10}k
                    </div>
                )}
            </div>

            {isActive && (
                <div className="absolute bottom-0 left-0 w-full h-[1px] bg-color-primary shadow-[0_0_10px_var(--color-primary)]"></div>
            )}
        </div>
    );

    const ForensicTable = ({ artifacts }) => {
        return (
            <div className="glass-panel overflow-hidden overflow-y-auto h-full border-none text-[11px]">
                <table className="w-full text-left border-collapse">
                    <thead className="bg-white/5 text-text-dim uppercase font-bold tracking-tighter">
                        <tr>
                            <th className="p-3">Sequence</th>
                            <th className="p-3">Intelligence Agent</th>
                            <th className="p-3">Model Engine</th>
                            <th className="p-3">Telemetry</th>
                            <th className="p-3 text-right">State</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-white/5">
                        {artifacts.map((art, i) => (
                            <tr key={i} className="hover:bg-white/5 transition-colors cursor-pointer" onClick={() => setSelectedStep(art)}>
                                <td className="p-3 font-mono opacity-30">{(i + 1).toString().padStart(2, '0')}</td>
                                <td className="p-3">
                                    <div className="flex items-center gap-2">
                                        <Bot className="w-3 h-3 text-color-primary" />
                                        <span className="font-bold">{art.agent}</span>
                                    </div>
                                </td>
                                <td className="p-3 font-mono text-text-dim">{art.model_used || "Standard"}</td>
                                <td className="p-3">
                                    <div className="flex items-center gap-3 text-text-dim">
                                        <span className="flex items-center gap-1"><Zap className="w-2.5 h-2.5" /> {art.tokens_used}</span>
                                        <span className="flex items-center gap-1"><Terminal className="w-2.5 h-2.5" /> Log Attached</span>
                                    </div>
                                </td>
                                <td className="p-3 text-right">
                                    <span style={{ color: `var(--color-${getStatusColor(art.status)})` }} className="font-bold uppercase tracking-widest text-[9px]">
                                        {art.status || "COMPLETED"}
                                    </span>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        );
    };

    return (
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 lg:h-[calc(100vh-140px)]">
            {/* Mission Panel */}
            <div className="lg:col-span-1 overflow-y-auto pr-2 space-y-8">
                <div>
                    <div className="flex items-center justify-between mb-4">
                        <h5 className="text-[10px] uppercase font-bold tracking-[0.2em] text-text-dim">Active Ops</h5>
                        <Badge variant="primary">{activeFlows.length}</Badge>
                    </div>
                    {activeFlows.length === 0 ? (
                        <div className="glass-panel p-8 flex flex-col items-center text-center opacity-50 border-dashed border-white/10">
                            <Activity className="w-8 h-8 mb-2 text-text-dim opacity-50" />
                            <div className="text-[10px] font-bold uppercase tracking-widest text-text-dim">No Active Missions</div>
                        </div>
                    ) : (
                        activeFlows.map(flow => <WorkflowCard key={flow.id} flow={flow} isActive={true} />)
                    )}
                </div>

                <div>
                    <h5 className="text-[10px] uppercase font-bold tracking-[0.2em] text-text-dim mb-4">Archive Records</h5>
                    {finishedFlows.length === 0 ? (
                        <div className="glass-panel p-8 flex flex-col items-center text-center opacity-50 border-dashed border-white/10">
                            <Layers className="w-8 h-8 mb-2 text-text-dim opacity-50" />
                            <div className="text-[10px] font-bold uppercase tracking-widest text-text-dim">No Archives</div>
                        </div>
                    ) : (
                        finishedFlows.slice().reverse().map(flow => <WorkflowCard key={flow.id} flow={flow} isActive={false} />)
                    )}
                </div>
            </div>

            {/* Tactical Display */}
            <div className="lg:col-span-3 flex flex-col gap-6 overflow-hidden">
                {!selectedRun ? (
                    <div className="glass-panel flex-1 flex flex-col items-center justify-center text-text-dim gap-4 border-dashed border-white/5 bg-transparent">
                        <Terminal className="w-12 h-12 opacity-10" />
                        <div className="text-sm opacity-30 font-light tracking-widest uppercase">Select Tactical Record for Inspection</div>
                    </div>
                ) : (
                    <>
                        {/* Topology Grid */}
                        <div className="flex-1 glass-panel flex flex-col min-h-[40%] bg-transparent border-white/10">
                            <div className="flex items-center justify-between p-4 border-b border-white/5 bg-white/5">
                                <div className="flex items-center gap-3">
                                    <Layers className="w-4 h-4 text-color-primary" />
                                    <span className="font-bold text-xs uppercase tracking-widest">Intelligence Topology</span>
                                </div>
                                <div className="flex items-center gap-2">
                                    <button className="glass-panel !p-1.5 !rounded-lg text-[10px] flex items-center gap-1">
                                        <Code className="w-2.5 h-2.5" /> Export DAG
                                    </button>
                                </div>
                            </div>
                            <div className="flex-1 overflow-hidden p-6">
                                <ExecutionTimeline
                                    executionData={selectedRun.artifact_store || []}
                                    serverMermaid={selectedRun.mermaid_graph}
                                    pipelineId={selectedRun.id}
                                />
                            </div>
                        </div>

                        {/* Forensic HUD */}
                        <div className="flex-1 min-h-[40%] flex flex-col gap-4 overflow-hidden">
                            <div className="flex items-center justify-between">
                                <div className="flex items-center gap-3">
                                    <Terminal className="w-4 h-4 text-color-primary" />
                                    <span className="font-bold text-xs uppercase tracking-widest">Forensic Inspection Log</span>
                                </div>
                            </div>
                            <ForensicTable artifacts={selectedRun.artifact_store || []} />
                        </div>
                    </>
                )}
            </div>

            {/* Step Inspection Modal (The RAW Transparency Window) */}
            <Modal
                isOpen={!!selectedStep}
                onClose={() => setSelectedStep(null)}
                title={`Forensic: ${selectedStep?.agent || 'Intelligence Trace'}`}
                className="max-w-4xl"
            >
                {selectedStep && (
                    <div className="space-y-6 text-xs">
                        <div className="grid grid-cols-4 gap-4">
                            <div className="glass-panel p-3 bg-white/5">
                                <div className="text-[10px] uppercase font-bold text-text-dim mb-1">Agent Identity</div>
                                <div className="font-bold text-color-primary">{selectedStep.agent}</div>
                            </div>
                            <div className="glass-panel p-3 bg-white/5">
                                <div className="text-[10px] uppercase font-bold text-text-dim mb-1">State</div>
                                <div className="font-bold text-color-success">{selectedStep.status || 'SUCCESS'}</div>
                            </div>
                            <div className="glass-panel p-3 bg-white/5">
                                <div className="text-[10px] uppercase font-bold text-text-dim mb-1">Latency</div>
                                <div className="font-bold font-mono">{selectedStep.duration_ms}ms</div>
                            </div>
                            <div className="glass-panel p-3 bg-white/5">
                                <div className="text-[10px] uppercase font-bold text-text-dim mb-1">Intelligence</div>
                                <div className="font-bold font-mono">{selectedStep.model_used}</div>
                            </div>
                        </div>

                        <div className="space-y-4">
                            {cognitiveZoom !== 'ghost' && (
                                <div className="glass-panel p-4 bg-black/40 border-color-primary/20">
                                    <div className="flex items-center gap-2 mb-2 text-color-primary">
                                        <Code className="w-4 h-4" />
                                        <span className="font-bold uppercase tracking-widest">Think-Stream Report</span>
                                    </div>
                                    <div className="max-h-40 overflow-y-auto font-mono text-text-main opacity-80 whitespace-pre-wrap leading-relaxed">
                                        {selectedStep.data?.message || selectedStep.data?.summary || 'No thought trace captured for this sequence.'}
                                    </div>
                                </div>
                            )}

                            {cognitiveZoom === 'forensic' && (
                                <div className="space-y-4">
                                    <div className="flex items-center gap-2 text-text-dim">
                                        <Eye className="w-4 h-4" />
                                        <span className="font-bold uppercase tracking-widest text-[10px]">Intelligence Telemetry</span>
                                    </div>

                                    <div className="glass-panel !p-6 bg-black/60 border-white/5 space-y-6">
                                        {/* SENT PROMPT HUD */}
                                        <div className="space-y-3">
                                            <div className="flex items-center justify-between">
                                                <span className="text-color-primary text-[9px] font-bold uppercase tracking-widest flex items-center gap-2">
                                                    <ArrowRight className="w-3 h-3" /> Sent Intelligence
                                                </span>
                                                <button className="text-[8px] text-text-dim hover:text-color-primary uppercase">Copy Fragment</button>
                                            </div>
                                            <div className="p-4 bg-white/5 rounded-lg border border-white/5 text-[11px] leading-relaxed text-text-dim italic font-light max-h-40 overflow-y-auto">
                                                {selectedStep.data?.raw_prompt || "Telemetry signal lost or unavailable."}
                                            </div>
                                        </div>

                                        {/* RECEIVED RESPONSE HUD */}
                                        <div className="space-y-3">
                                            <div className="flex items-center justify-between">
                                                <span className="text-color-secondary text-[9px] font-bold uppercase tracking-widest flex items-center gap-2">
                                                    <CheckCircle className="w-3 h-3" /> Received Response
                                                </span>
                                                <Badge variant="outline" className="text-[8px] opacity-40">Verified</Badge>
                                            </div>
                                            <div className="p-4 bg-color-secondary/5 rounded-lg border border-color-secondary/10 text-[11px] leading-relaxed font-mono max-h-60 overflow-y-auto">
                                                {selectedStep.data?.raw_response || "No response payload captured."}
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            )}

                            {cognitiveZoom === 'ghost' && (
                                <div className="text-center py-10 opacity-20">
                                    <EyeOff className="w-8 h-8 mx-auto mb-2" />
                                    <div className="uppercase tracking-[0.3em] font-bold">Cognitive Zoom: Ghost Mode</div>
                                    <div className="text-[10px]">Intelligence stream suppressed by HUD preferences</div>
                                </div>
                            )}
                        </div>
                    </div>
                )}
            </Modal>
        </div>
    );
};

