import React, { useState, useEffect } from 'react';
import { Bot, ChevronRight, HelpCircle, Wrench, Shield, Zap, Activity, Clock, DollarSign, Terminal } from 'lucide-react';
import { Card, Badge, Modal, DataVisualizer } from './UIComponents';

const API_BASE = `${window.location.origin}/api`;

export const AgentsTab = ({ refreshTrigger }) => {
    const [agents, setAgents] = useState([]);
    const [selectedAgent, setSelectedAgent] = useState(null);
    const [history, setHistory] = useState([]);
    const [agentMetrics, setAgentMetrics] = useState({});
    const [selectedHistory, setSelectedHistory] = useState(null);

    useEffect(() => {
        if (selectedAgent) {
            Promise.all([
                fetch(`${API_BASE}/agents/${selectedAgent}/history`)  // Fixed endpoint
                    .then(res => res.json())
                    .then(data => setHistory(data.history || [])),
                fetch(`${API_BASE}/agents/${selectedAgent}/metrics`)  // Fixed endpoint
                    .then(res => res.json())
                    .then(data => setAgentMetrics(data))
            ]).catch(console.error);
        }
    }, [selectedAgent, refreshTrigger]);

    useEffect(() => {
        fetch(`${API_BASE}/agents`)  // Fixed endpoint
            .then(res => res.json())
            .then(data => setAgents(data.agents || []))
            .catch(console.error);
    }, [refreshTrigger]);

    const formatDateTime = (timestamp) => {
        if (!timestamp) return 'N/A';
        return new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    };

    return (
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3 stagger-entry">
            {agents.length === 0 && (
                <div className="col-span-full flex flex-col items-center justify-center p-12 glass-panel border-dashed border-white/10 opacity-50">
                    <Bot className="w-12 h-12 mb-4 text-text-dim" />
                    <h3 className="text-sm font-bold uppercase tracking-widest text-text-dim">No Agents Detected</h3>
                    <p className="text-xs mt-2 text-center max-w-sm">The Neural Coalition is offline or initializing. Check Kernel logs.</p>
                </div>
            )}
            {agents.map(agent => (
                <div
                    key={agent.name}
                    className="obsidian-card glass-panel cursor-pointer group hover:border-color-primary/30"
                    onClick={() => setSelectedAgent(agent.name)}
                >
                    <div className="flex items-center justify-between mb-4">
                        <div className="flex items-center gap-3">
                            <Bot className="w-5 h-5 text-color-primary" />
                            <h3 className="font-bold uppercase tracking-widest text-sm">{agent.name}</h3>
                        </div>
                        <Badge variant="primary">{agent.role}</Badge>
                    </div>

                    <div className="space-y-4">
                        <div className="flex flex-col gap-1">
                            <span className="text-[10px] uppercase font-bold text-text-dim">Operational Protocols</span>
                            <div className="flex flex-wrap gap-1">
                                {agent.allowed_tools.slice(0, 3).map(tool => (
                                    <Badge key={tool} variant="outline" className="!px-1.5 !py-0 !text-[8px] opacity-60">{tool}</Badge>
                                ))}
                                {agent.allowed_tools.length > 3 && <span className="text-[10px] opacity-40">+{agent.allowed_tools.length - 3}</span>}
                            </div>
                        </div>

                        <div className="grid grid-cols-2 gap-4 pt-4 border-t border-white/5">
                            <div>
                                <span className="text-[9px] uppercase font-bold text-text-dim block">Intelligence</span>
                                <span className="text-[10px] font-mono text-color-secondary">{agent.models?.primary || 'Auto-Scale'}</span>
                            </div>
                            <div className="text-right">
                                <span className="text-[9px] uppercase font-bold text-text-dim block">Success Rate</span>
                                <span className="text-[10px] font-mono text-color-success">98.2%</span>
                            </div>
                        </div>
                    </div>

                    <div className="mt-4 flex justify-between items-center text-[10px] uppercase font-bold text-text-dim opacity-40 group-hover:opacity-100 transition-opacity">
                        <span>Inspect Neural Core</span>
                        <ChevronRight className="w-3 h-3 text-color-primary" />
                    </div>
                </div>
            ))}

            <Modal
                isOpen={!!selectedAgent}
                onClose={() => setSelectedAgent(null)}
                title={`Neural Interface: ${selectedAgent}`}
                className="max-w-4xl"
            >
                <div className="space-y-10">
                    {/* Performance Metrics */}
                    <div className="grid grid-cols-4 gap-4">
                        <div className="glass-panel p-4 bg-white/5">
                            <div className="flex items-center gap-2 mb-2 text-text-dim">
                                <Zap className="w-4 h-4" />
                                <span className="text-[9px] uppercase font-bold tracking-widest">Executions</span>
                            </div>
                            <div className="text-2xl font-bold">{agentMetrics.total_executions || 0}</div>
                        </div>
                        <div className="glass-panel p-4 bg-white/5">
                            <div className="flex items-center gap-2 mb-2 text-color-success">
                                <Activity className="w-4 h-4" />
                                <span className="text-[9px] uppercase font-bold tracking-widest">Stability</span>
                            </div>
                            <div className="text-2xl font-bold">{((agentMetrics.success_rate || 0.98) * 100).toFixed(1)}%</div>
                        </div>
                        <div className="glass-panel p-4 bg-white/5">
                            <div className="flex items-center gap-2 mb-2 text-color-secondary">
                                <Clock className="w-4 h-4" />
                                <span className="text-[9px] uppercase font-bold tracking-widest">Avg Latency</span>
                            </div>
                            <div className="text-2xl font-bold">{agentMetrics.avg_execution_time_ms || 0}ms</div>
                        </div>
                        <div className="glass-panel p-4 bg-white/5">
                            <div className="flex items-center gap-2 mb-2 text-color-warning">
                                <DollarSign className="w-4 h-4" />
                                <span className="text-[9px] uppercase font-bold tracking-widest">Usage Cost</span>
                            </div>
                            <div className="text-2xl font-bold">${(agentMetrics.total_cost_usd || 0).toFixed(4)}</div>
                        </div>
                    </div>

                    {/* V4.3 Sovereign Dry-Run Validation */}
                    <div className="glass-panel p-6 bg-color-primary/5 border-color-primary/20">
                        <div className="flex items-center justify-between mb-4">
                            <div className="flex items-center gap-3">
                                <Shield className="w-5 h-5 text-color-primary" />
                                <div>
                                    <h4 className="text-sm font-bold uppercase tracking-[0.2em]">Neural Safety Validation</h4>
                                    <p className="text-[10px] text-text-dim">Dry-run verification of tool protocols and laws</p>
                                </div>
                            </div>
                            <button
                                onClick={async () => {
                                    const res = await fetch(`${API_BASE}/validate/agent/${selectedAgent}`);
                                    const data = await res.json();
                                    alert(`Validation Results for ${selectedAgent}:\n\n` +
                                        `Protocol Integrity: ${data.checks.protocol_integrity}\n` +
                                        `Model Routing: ${data.checks.model_routing}\n` +
                                        `Security: ${data.checks.security_clearance}`);
                                }}
                                className="nav-item !bg-color-primary !text-black font-bold uppercase !text-[10px] !py-2 !px-4"
                            >
                                Run Dry-Run Check
                            </button>
                        </div>
                    </div>

                    {/* Registry Trace */}
                    <div>
                        <div className="flex items-center gap-3 mb-4">
                            <Terminal className="w-4 h-4 text-color-primary" />
                            <h5 className="text-[10px] uppercase font-bold tracking-[0.2em] text-text-dim">Neural Mission History</h5>
                        </div>
                        <div className="space-y-2">
                            {history.slice().reverse().map((entry, i) => (
                                <div
                                    key={i}
                                    className="glass-panel !p-4 bg-white/5 hover:bg-white/10 transition-colors cursor-pointer border-none flex items-center justify-between"
                                    onClick={() => setSelectedHistory(entry)}
                                >
                                    <div className="flex flex-col gap-1">
                                        <span className="text-xs font-bold leading-tight line-clamp-1">{entry.task || "Operational objective..."}</span>
                                        <span className="text-[9px] font-mono text-text-dim uppercase tracking-tighter">{formatDateTime(entry.timestamp)}</span>
                                    </div>
                                    <div className="flex items-center gap-4">
                                        <span className="text-[10px] font-mono text-color-primary">{entry.execution_time_ms}ms</span>
                                        <Badge variant={entry.status?.toLowerCase() === "success" ? "success" : "danger"}>{entry.status}</Badge>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </Modal>

            {/* Forensic Mission View */}
            <Modal
                isOpen={!!selectedHistory}
                onClose={() => setSelectedHistory(null)}
                title="Mission Tactical Report"
                className="max-w-3xl"
            >
                {selectedHistory && (
                    <div className="space-y-6">
                        <div className="glass-panel !p-4 bg-white/5 border-color-primary/20">
                            <div className="text-[10px] uppercase font-bold text-color-primary mb-2">Original Objective</div>
                            <div className="text-sm italic font-light leading-relaxed">{selectedHistory.task}</div>
                        </div>

                        <div className="space-y-4">
                            <div className="flex items-center gap-3">
                                <Zap className="w-4 h-4 text-color-secondary" />
                                <h5 className="text-[10px] uppercase font-bold tracking-[0.2em] text-text-dim">Execution Artifacts</h5>
                            </div>
                            <div className="glass-panel !p-6 bg-black/40 text-xs">
                                <DataVisualizer data={selectedHistory.data} />
                            </div>
                        </div>
                    </div>
                )}
            </Modal>
        </div>
    );
};
