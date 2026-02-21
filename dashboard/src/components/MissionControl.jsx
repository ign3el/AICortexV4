import React, { useState, useEffect } from 'react';
import {
    Activity, Shield, CheckCircle2, XCircle, Clock,
    ChevronRight, Terminal, Database, Cpu, Eye,
    MessageSquare, History, Search, Zap, Layers
} from 'lucide-react';
import { Badge, Card, Modal } from './UIComponents';
import { PipelineView } from './PipelineView';

export const MissionControl = ({ kernelState, brainData }) => {
    const [activeMission, setActiveMission] = useState(null);
    const [history, setHistory] = useState([]);
    const [showTrace, setShowTrace] = useState(false);
    const [selectedTraceData, setSelectedTraceData] = useState(null);

    // Sync active mission from kernelState
    useEffect(() => {
        if (kernelState?.workflow_state?.active?.length > 0) {
            // Pick the most recent active one as default
            setActiveMission(kernelState.workflow_state.active[0]);
        }

        // Sync history
        if (kernelState?.workflow_state?.finished) {
            setHistory(kernelState.workflow_state.finished.slice().reverse());
        }
    }, [kernelState]);

    const handleSelectMission = (mission) => {
        setActiveMission(mission);
    };

    const renderSovereignReport = (report) => {
        if (!report) return <div className="text-text-dim italic opacity-40">No Sovereign report available.</div>;

        // Simple markdown parser for the specific Sovereign structure
        const lines = report.split('\n');
        return (
            <div className="sovereign-report font-mono text-sm space-y-2">
                {lines.map((line, i) => {
                    if (line.startsWith('# ')) {
                        return <h1 key={i} className="text-color-primary font-bold text-lg mt-4 border-b border-color-primary/20 pb-1">{line.substring(2)}</h1>;
                    }
                    if (line.startsWith('### ')) {
                        return <h3 key={i} className="text-color-secondary font-bold text-md mt-4 flex items-center gap-2"><div className="w-1 h-4 bg-color-secondary"></div>{line.substring(4)}</h3>;
                    }
                    if (line.startsWith('- ')) {
                        const icon = line.match(/^[✅⏳❌🟡⚪]/);
                        const content = line.substring(2);
                        return (
                            <div key={i} className="flex items-center gap-2 pl-2">
                                <span className="opacity-80">{line.substring(2, 3)}</span>
                                <span className={line.includes('⏳') || line.includes('🟡') ? 'text-color-warning' : ''}>{line.substring(4)}</span>
                            </div>
                        );
                    }
                    if (line.startsWith('**FROM:**') || line.startsWith('**TO:**') || line.startsWith('**TASK:**')) {
                        const [label, ...val] = line.split(':');
                        return (
                            <div key={i} className="text-[11px] opacity-60">
                                <span className="text-color-primary">{label}:</span> {val.join(':')}
                            </div>
                        );
                    }
                    return <div key={i} className="text-text-dim pl-4">{line}</div>;
                })}
            </div>
        );
    };

    return (
        <div className="mission-control-wrapper h-full flex gap-4 animate-entry">
            {/* Sidebar: Mission Pulse & History */}
            <aside className="w-80 flex flex-col gap-4 h-full overflow-hidden">
                <Card className="flex-1 flex flex-col overflow-hidden bg-black/40 border-white/5">
                    <div className="p-3 border-b border-white/10 flex items-center justify-between">
                        <div className="flex items-center gap-2">
                            <History className="w-4 h-4 text-color-primary" />
                            <span className="text-xs font-bold uppercase tracking-widest">Mission Log</span>
                        </div>
                        <Search className="w-3 h-3 opacity-40 cursor-pointer" />
                    </div>

                    <div className="flex-1 overflow-y-auto p-2 space-y-2">
                        {/* Active Missions */}
                        {kernelState?.workflow_state?.active?.map(m => (
                            <div
                                key={m.id}
                                onClick={() => handleSelectMission(m)}
                                className={`mission-item p-3 rounded border cursor-pointer transition-all ${activeMission?.id === m.id ? 'border-color-primary bg-color-primary/10' : 'border-white/5 bg-white/5 hover:bg-white/10'
                                    }`}
                            >
                                <div className="flex justify-between items-start mb-1">
                                    <div className="flex items-center gap-2">
                                        <div className="w-2 h-2 rounded-full bg-color-warning animate-pulse" />
                                        <span className="text-[10px] uppercase font-bold text-color-warning">In Progress</span>
                                    </div>
                                    <span className="text-[9px] font-mono opacity-40">#{m.id.substring(0, 8)}</span>
                                </div>
                                <div className="text-xs font-bold truncate">{m.task || 'Autonomous Execution'}</div>
                                <div className="flex items-center gap-2 mt-2">
                                    <Badge variant="outline" className="text-[8px] h-4 bg-black/40">{m.agent}</Badge>
                                </div>
                            </div>
                        ))}

                        {/* Recent History */}
                        <div className="text-[9px] uppercase tracking-widest text-text-dim font-bold mt-4 mb-2 pl-1">Historical Archives</div>
                        {history.map(m => (
                            <div
                                key={m.id}
                                onClick={() => handleSelectMission(m)}
                                className={`mission-item p-3 rounded border cursor-pointer transition-all ${activeMission?.id === m.id ? 'border-color-primary bg-color-primary/5' : 'border-white/5 bg-black/20 hover:bg-white/5'
                                    }`}
                            >
                                <div className="flex justify-between items-start mb-1">
                                    <div className="flex items-center gap-2">
                                        {m.status === 'success' ? (
                                            <CheckCircle2 className="w-3 h-3 text-color-success" />
                                        ) : (
                                            <XCircle className="w-3 h-3 text-color-danger" />
                                        )}
                                        <span className={`text-[10px] uppercase font-bold ${m.status === 'success' ? 'text-color-success' : 'text-color-danger'}`}>
                                            {m.status}
                                        </span>
                                    </div>
                                    <span className="text-[9px] font-mono opacity-40">{m.timestamp?.split(' ')[1]}</span>
                                </div>
                                <div className="text-xs opacity-80 truncate">{m.task}</div>
                                <div className="flex items-center justify-between mt-2">
                                    <span className="text-[9px] opacity-40 font-mono">{m.agent}</span>
                                    {m.sovereign_summary && (
                                        <Zap className="w-3 h-3 text-color-primary animate-pulse" />
                                    )}
                                </div>
                            </div>
                        ))}
                    </div>
                </Card>
            </aside>

            {/* Main Stage: War Room Console */}
            <main className="flex-1 flex flex-col gap-4 h-full overflow-hidden">
                {!activeMission ? (
                    <div className="flex-1 flex flex-col items-center justify-center glass-panel opacity-40">
                        <Activity className="w-16 h-16 mb-4 text-text-dim animate-pulse" />
                        <h2 className="text-lg font-bold uppercase tracking-tighter">No Active Mission Signal</h2>
                        <p className="text-xs mt-2">Select a mission from the log or initiate a new task.</p>
                    </div>
                ) : (
                    <>
                        {/* Summary Header */}
                        <Card className="p-6 bg-gradient-to-br from-black/80 to-[#0a0a1f] border-white/10 relative overflow-hidden">
                            <div className="absolute top-0 right-0 p-4 flex gap-2">
                                {activeMission.metadata && (
                                    <button
                                        onClick={() => {
                                            setSelectedTraceData(activeMission.metadata);
                                            setShowTrace(true);
                                        }}
                                        className="glass-panel !p-2 !px-4 text-[10px] font-bold flex items-center gap-2 hover:bg-color-primary/20 hover:text-color-primary transition-all"
                                    >
                                        <Terminal className="w-3 h-3" />
                                        OPEN RAW AI TRACE
                                    </button>
                                )}
                                <Badge variant={activeMission.status === 'success' ? 'success' : activeMission.status === 'running' ? 'warning' : 'danger'}>
                                    {activeMission.status?.toUpperCase() || 'UNKNOWN'}
                                </Badge>
                            </div>

                            <div className="flex gap-6 items-start">
                                <div className="p-4 bg-color-primary/10 rounded-xl border border-color-primary/20">
                                    <Cpu className="w-10 h-10 text-color-primary" />
                                </div>
                                <div className="flex-1">
                                    <div className="flex items-center gap-3 mb-1">
                                        <span className="text-xs font-mono text-color-primary tracking-widest">{activeMission.agent}</span>
                                        <div className="w-1 h-1 rounded-full bg-white/20"></div>
                                        <span className="text-[10px] opacity-40 font-mono italic">{activeMission.id}</span>
                                    </div>
                                    <h1 className="text-2xl font-bold tracking-tight mb-4">{activeMission.task}</h1>

                                    <div className="flex gap-8">
                                        <div className="flex flex-col">
                                            <span className="text-[9px] uppercase font-bold text-text-dim">Execution Time</span>
                                            <div className="flex items-center gap-2 mt-1">
                                                <Clock className="w-3 h-3 text-color-secondary" />
                                                <span className="text-sm font-mono text-text-bright">
                                                    {activeMission.execution_time_ms ? `${activeMission.execution_time_ms}ms` : '---'}
                                                </span>
                                            </div>
                                        </div>
                                        <div className="flex flex-col">
                                            <span className="text-[9px] uppercase font-bold text-text-dim">Token Consumption</span>
                                            <div className="flex items-center gap-2 mt-1">
                                                <Database className="w-3 h-3 text-color-success" />
                                                <span className="text-sm font-mono text-text-bright">
                                                    {activeMission.data?.api_requests ? `${activeMission.data.tokens_used || 0}` : '---'}
                                                </span>
                                            </div>
                                        </div>
                                        <div className="flex flex-col">
                                            <span className="text-[9px] uppercase font-bold text-text-dim">Workflow Engine</span>
                                            <div className="flex items-center gap-2 mt-1">
                                                <Shield className="w-3 h-3 text-color-warning" />
                                                <span className="text-sm font-mono text-text-bright uppercase">
                                                    {activeMission.workflow || 'Standalone'}
                                                </span>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </Card>

                        <div className="grid grid-cols-2 gap-4 flex-1 overflow-hidden">
                            {/* Left: Sovereign Report & Checklist */}
                            <Card className="flex flex-col overflow-hidden bg-black/60 border-white/5">
                                <div className="p-3 border-b border-white/10 bg-white/5 flex items-center gap-2">
                                    <Terminal className="w-4 h-4 text-color-primary" />
                                    <span className="text-xs font-bold uppercase tracking-widest">Sovereign Protocol Output</span>
                                </div>
                                <div className="flex-1 overflow-y-auto p-6 scrollbar-thin">
                                    {activeMission.status === 'running' ? (
                                        renderSovereignReport(activeMission.sovereign_announcement)
                                    ) : (
                                        renderSovereignReport(activeMission.sovereign_summary)
                                    )}
                                </div>
                            </Card>

                            {/* Right: Forensic Graph & Artifacts */}
                            <Card className="flex flex-col overflow-hidden bg-black/60 border-white/5">
                                <div className="p-3 border-b border-white/10 bg-white/5 flex items-center justify-between">
                                    <div className="flex items-center gap-2">
                                        <Layers className="w-4 h-4 text-color-secondary" />
                                        <span className="text-xs font-bold uppercase tracking-widest">Forensic Architecture</span>
                                    </div>
                                    <Badge variant="outline" className="text-[9px]">LIVE_STREAM</Badge>
                                </div>
                                <div className="flex-1 overflow-y-auto p-4 flex flex-col pt-8">
                                    {activeMission.mermaid_graph ? (
                                        <div className="mermaid-container w-full h-[300px] flex items-center justify-center mb-8">
                                            <pre className="text-[10px] text-color-primary font-mono opacity-60">
                                                {/* In a real app, this would be rendered as a SVG by Mermaid */}
                                                [Mermaid Graph Visualization: {activeMission.agent}]
                                                {/* We could potentially re-use components from PipelineView.jsx */}
                                            </pre>
                                        </div>
                                    ) : (
                                        <div className="flex-1 flex flex-col items-center justify-center opacity-30">
                                            <Activity className="w-12 h-12 mb-2" />
                                            <span className="text-[10px] uppercase font-bold">No Graph Data</span>
                                        </div>
                                    )}

                                    <div className="border-t border-white/10 pt-4 mt-auto">
                                        <div className="text-[10px] uppercase font-bold mb-3 opacity-60">Captured Artifacts</div>
                                        <div className="space-y-2">
                                            {activeMission.artifact_store?.length > 0 ? (
                                                activeMission.artifact_store.map((art, idx) => (
                                                    <div key={idx} className="flex items-center justify-between p-2 rounded bg-white/5 border border-white/10">
                                                        <div className="flex items-center gap-2">
                                                            <Database className="w-3 h-3 text-color-success" />
                                                            <span className="text-[11px] font-mono">{art.step_id || 'Global'}</span>
                                                        </div>
                                                        <Badge variant="outline" className="text-[9px]">{art.status?.toUpperCase()}</Badge>
                                                    </div>
                                                ))
                                            ) : (
                                                <div className="text-[10px] italic opacity-30">No artifacts captured yet.</div>
                                            )}
                                        </div>
                                    </div>
                                </div>
                            </Card>
                        </div>
                    </>
                )}
            </main>

            {/* AI Trace Modal */}
            <Modal
                isOpen={showTrace}
                onClose={() => setShowTrace(false)}
                title="Sovereign AI Trace Transparency"
                className="max-w-5xl h-[85vh]"
            >
                <div className="flex flex-col h-full overflow-hidden bg-[#050510] border border-white/10 rounded-lg">
                    <div className="p-4 border-b border-white/10 flex items-center justify-between bg-white/5">
                        <div className="flex items-center gap-3">
                            <Terminal className="w-5 h-5 text-color-primary" />
                            <div>
                                <h3 className="text-sm font-bold uppercase tracking-widest text-color-primary">Raw Neural Trace</h3>
                                <p className="text-[10px] text-text-dim">Forensic reconstruction of Agent-to-LLM interaction</p>
                            </div>
                        </div>
                        <div className="flex gap-2">
                            <Badge variant="outline" className="font-mono">{selectedTraceData?.tier_used?.toUpperCase()}</Badge>
                            <Badge variant="secondary" className="font-mono text-[9px]">{selectedTraceData?.latency_sec?.toFixed(2)}s Latency</Badge>
                        </div>
                    </div>

                    <div className="flex-1 overflow-y-auto p-6 space-y-8 scrollbar-thin">
                        {/* Messages Trace */}
                        <div className="space-y-4">
                            <div className="flex items-center gap-2 mb-4">
                                <MessageSquare className="w-4 h-4 text-color-secondary" />
                                <span className="text-xs font-bold uppercase tracking-widest">Sent Prompt (Messages Array)</span>
                            </div>

                            {selectedTraceData?.raw_messages?.map((msg, i) => (
                                <div key={i} className={`p-4 rounded-lg border ${msg.role === 'system' ? 'border-color-warning/30 bg-color-warning/5' :
                                    msg.role === 'assistant' ? 'border-color-primary/30 bg-color-primary/5' :
                                        'border-white/10 bg-white/5'
                                    }`}>
                                    <div className="flex items-center justify-between mb-2">
                                        <Badge variant={
                                            msg.role === 'system' ? 'warning' :
                                                msg.role === 'assistant' ? 'primary' : 'outline'
                                        } className="text-[9px] uppercase">{msg.role}</Badge>
                                    </div>
                                    <pre className="text-xs font-mono whitespace-pre-wrap text-text-dim/80 leading-relaxed">
                                        {msg.content}
                                    </pre>
                                </div>
                            ))}
                        </div>

                        {/* Raw Content Trace */}
                        <div className="space-y-4 pt-4">
                            <div className="flex items-center gap-2 mb-4">
                                <Eye className="w-4 h-4 text-color-success" />
                                <span className="text-xs font-bold uppercase tracking-widest">Received Response (Verbatim)</span>
                            </div>

                            <div className="p-6 rounded-lg border border-color-success/30 bg-color-success/5 font-mono text-xs whitespace-pre-wrap text-color-success/90 leading-relaxed shadow-[inset_0_0_20px_rgba(16,185,129,0.05)]">
                                {selectedTraceData?.raw_response || "_Internal response payload only_"}
                            </div>
                        </div>
                    </div>

                    <div className="p-3 border-t border-white/10 text-center bg-black/40">
                        <span className="text-[9px] text-text-dim opacity-40 uppercase tracking-[0.2em]">Verified Sovereign Trace Log • {new Date().toISOString()}</span>
                    </div>
                </div>
            </Modal>
        </div>
    );
};
