import React, { useState, useEffect } from 'react';
import { Bot, ChevronRight, Server, Zap, Globe, Shield, Activity, Share2 } from 'lucide-react';
import { Card, Badge, Modal, cn } from './UIComponents';

const API_BASE = `${window.location.origin}/api`;

export const ModelAnalyzer = ({ lastRefreshed }) => {
    const [models, setModels] = useState([]);
    const [agentStats, setAgentStats] = useState({});
    const [selectedAgent, setSelectedAgent] = useState(null);

    useEffect(() => {
        const fetchModels = async () => {
            try {
                const response = await fetch(`${API_BASE}/models`);
                const data = await response.json();
                setModels(data.orchestrator_models || []);
                setAgentStats(data.agent_model_stats || {});
            } catch (e) {
                console.error(`Models fetch error: ${e.message}`);
            }
        };
        fetchModels();
    }, [lastRefreshed]);

    const tiers = {
        "elite": { color: "var(--color-secondary)", icon: Zap, label: "Neural Elite (Logic)" },
        "performance": { color: "var(--color-primary)", icon: Activity, label: "High Performance" },
        "pulse": { color: "var(--color-success)", icon: Globe, label: "Real-time Pulse" }
    };

    return (
        <div className="space-y-12">
            {/* Model Grid Tiers */}
            <div className="space-y-6">
                <div>
                    <h5 className="text-[10px] uppercase font-bold tracking-[0.2em] text-text-dim mb-4">Intelligence Grid: Active Tiers</h5>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                        {Object.entries(tiers).map(([key, cfg]) => (
                            <div key={key} className="glass-panel !p-6 bg-white/5 border-none">
                                <div className="flex items-center gap-3 mb-4">
                                    <cfg.icon className="w-5 h-5" style={{ color: cfg.color }} />
                                    <span className="text-xs font-bold uppercase tracking-widest">{cfg.label}</span>
                                </div>
                                <div className="space-y-3">
                                    {models.filter(m => m.tier === key).map(m => (
                                        <div key={m.name} className="flex items-center justify-between">
                                            <span className="text-[11px] font-mono opacity-80">{m.name}</span>
                                            <Badge variant="outline" className="!text-[8px] opacity-40">{m.provider}</Badge>
                                        </div>
                                    ))}
                                    {models.filter(m => m.tier === key).length === 0 && (
                                        <div className="text-[10px] opacity-20 italic">No assigned engines</div>
                                    )}
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            </div>

            {/* Agent-Model Statistics Section */}
            {Object.keys(agentStats).length > 0 && (
                <div className="space-y-6">
                    <div className="flex items-center justify-between">
                        <h5 className="text-[10px] uppercase font-bold tracking-[0.2em] text-text-dim">Neural Flow Analysis</h5>
                        <Share2 className="w-4 h-4 text-color-primary opacity-30" />
                    </div>
                    <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-4">
                        {Object.entries(agentStats).map(([agentName, modelData]) => (
                            <div
                                key={agentName}
                                className="glass-panel !p-4 cursor-pointer hover:bg-white/5 transition-colors border-none group"
                                onClick={() => setSelectedAgent({ agent: agentName, models: modelData })}
                            >
                                <div className="flex justify-between items-start mb-3">
                                    <div className="flex items-center gap-2">
                                        <Bot className="w-4 h-4 text-color-primary opacity-40" />
                                        <h4 className="font-bold text-[11px] tracking-tight">{agentName}</h4>
                                    </div>
                                    <ChevronRight className="w-3 h-3 text-text-dim opacity-20 group-hover:opacity-100 transition-opacity" />
                                </div>
                                <div className="space-y-1">
                                    {Object.entries(modelData).slice(0, 2).map(([model, stats]) => (
                                        <div key={model} className="text-[9px] flex justify-between font-mono">
                                            <span className="truncate max-w-[150px] opacity-60">{model.split('/').pop()}</span>
                                            <span className="text-color-primary">{stats.calls}</span>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Agent Detail Modal */}
            {selectedAgent && (
                <Modal
                    isOpen={!!selectedAgent}
                    onClose={() => setSelectedAgent(null)}
                    title={`Model Synergy: ${selectedAgent.agent}`}
                    className="max-w-3xl"
                >
                    <div className="space-y-4">
                        {Object.entries(selectedAgent.models).map(([model, stats]) => (
                            <div key={model} className="glass-panel !p-6 bg-white/5 border-none">
                                <div className="flex justify-between items-start mb-4">
                                    <div className="flex flex-col gap-1">
                                        <h4 className="font-mono text-xs font-bold text-color-primary">{model}</h4>
                                        <span className="text-[10px] text-text-dim opacity-60 uppercase font-bold tracking-widest">Active Neural Link</span>
                                    </div>
                                    <Badge variant={stats.errors > 0 ? "danger" : "success"}>
                                        {stats.errors > 0 ? `${stats.errors} DISRUPTIONS` : "STABLE LINK"}
                                    </Badge>
                                </div>
                                <div className="grid grid-cols-3 gap-8 pt-4 border-t border-white/5">
                                    <div>
                                        <span className="text-[8px] uppercase font-bold text-text-dim block mb-1">Signal Intensity</span>
                                        <div className="text-2xl font-bold font-mono tracking-tighter">{stats.calls} <span className="text-[10px] font-normal opacity-30">CALLS</span></div>
                                    </div>
                                    <div>
                                        <span className="text-[8px] uppercase font-bold text-text-dim block mb-1">Data Volume</span>
                                        <div className="text-2xl font-bold font-mono tracking-tighter">{(stats.tokens / 1000).toFixed(1)} <span className="text-[10px] font-normal opacity-30">K-TOKS</span></div>
                                    </div>
                                    <div>
                                        <span className="text-[8px] uppercase font-bold text-text-dim block mb-1">Efficiency</span>
                                        <div className="text-2xl font-bold font-mono tracking-tighter">{Math.round(stats.tokens / stats.calls)} <span className="text-[10px] font-normal opacity-30">T/C</span></div>
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                </Modal>
            )}
        </div>
    );
};
