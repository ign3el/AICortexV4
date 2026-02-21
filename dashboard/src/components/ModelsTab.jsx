import React, { useState, useEffect } from 'react';
import { Database, Save, AlertTriangle, RefreshCw, Layers, Plus, Trash2, Cpu, Globe, Shield } from 'lucide-react';
import { Card, Badge, Modal, Combobox } from './UIComponents';

const API_BASE = `${window.location.origin}/api`;

const PROVIDERS = ["openrouter", "anthropic", "native", "custom"];

const POPULAR_MODELS = {
    "openrouter": [
        "deepseek/deepseek-r1-0528:free",
        "qwen/qwen3-coder:free",
        "meta-llama/llama-3.3-70b-instruct:free",
        "mistralai/mistral-small-3.1-24b:free",
        "anthropic/claude-3-5-sonnet-latest"
    ],
    "anthropic": ["claude-3-5-sonnet-latest", "claude-3-opus-20240229"],
    "native": ["native_ide_llm"]
};

export const ModelsTab = () => {
    const [config, setConfig] = useState(null);
    const [telemetry, setTelemetry] = useState(null);
    const [isSaving, setIsSaving] = useState(false);
    const [error, setError] = useState(null);
    const [isAdding, setIsAdding] = useState(false);
    const [newCatName, setNewCatName] = useState("");

    const fetchConfig = async () => {
        try {
            const res = await fetch(`${API_BASE}/config/models`);
            const data = await res.json();
            setConfig(data);
        } catch (err) {
            setError("Failed to fetch model configuration");
        }
    };

    const fetchTelemetry = async () => {
        try {
            const res = await fetch(`${API_BASE}/telemetry`);
            const data = await res.json();
            if (data.status === "success") setTelemetry(data.providers);
        } catch (err) {
            console.error("Telemetry fetch failed", err);
        }
    };

    useEffect(() => {
        fetchConfig();
        fetchTelemetry();
        const interval = setInterval(fetchTelemetry, 30000); // Telemetry poll as backup
        return () => clearInterval(interval);
    }, []);

    const handleSave = async (updatedConfig) => {
        setIsSaving(true);
        setError(null);
        try {
            const res = await fetch(`${API_BASE}/config/models`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(updatedConfig)
            });
            const data = await res.json();
            if (data.status === "success") {
                setConfig(updatedConfig);
            } else {
                setError(data.message);
            }
        } catch (err) {
            setError("Failed to sync registry");
        } finally {
            setIsSaving(false);
        }
    };

    const updateTier = (category, tier, field, value) => {
        const newConfig = { ...config };
        newConfig[category][tier][field] = value;
        handleSave(newConfig);
    };

    const handleAddCategory = () => {
        if (!newCatName.trim()) return;
        const safeName = newCatName.toLowerCase().replace(/[^a-z0-9_]/g, '_');

        const newConfig = { ...config };
        newConfig[safeName] = {
            "agents": [],
            "tier1_primary": { "provider": "openrouter", "model": "meta-llama/llama-3.3-70b-instruct:free", "timeout": 30 },
            "tier2_fallback": { "provider": "openrouter", "model": "deepseek/deepseek-r1-0528:free", "timeout": 45 },
            "tier3_safety": { "provider": "native", "model": "native_ide_llm" }
        };
        handleSave(newConfig);
        setIsAdding(false);
        setNewCatName("");
    };

    const CategoryCard = ({ id, data }) => (
        <div className="glass-panel !p-6 bg-white/5 border-white/5 space-y-6">
            <div className="flex items-center justify-between border-b border-white/5 pb-4">
                <div className="flex items-center gap-3">
                    <Cpu className="w-5 h-5 text-color-primary" />
                    <div>
                        <h3 className="text-sm font-bold uppercase tracking-widest">{id.replace('_', ' ')}</h3>
                        <div className="flex gap-1 mt-1">
                            {data.agents?.map(a => <Badge key={a} variant="outline" className="text-[8px] opacity-40">{a}</Badge>)}
                            <button className="text-[8px] opacity-30 hover:opacity-100 hover:text-color-primary flex items-center gap-1 border border-white/10 rounded px-1.5 transition-colors">
                                <Plus className="w-2 h-2" /> Add Agent
                            </button>
                        </div>
                    </div>
                </div>
                <div className="flex items-center gap-2">
                    <Badge variant="primary">{data.agents?.length || 0} AGENTS</Badge>
                    {id !== "default" && (
                        <button
                            onClick={() => {
                                const newConfig = { ...config };
                                delete newConfig[id];
                                handleSave(newConfig);
                            }}
                            className="p-1.5 hover:bg-red-500/20 rounded text-red-400 opacity-50 hover:opacity-100 transition-colors"
                        >
                            <Trash2 className="w-3 h-3" />
                        </button>
                    )}
                </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {["tier1_primary", "tier2_fallback", "tier3_safety"].map((tier, idx) => (
                    <div key={tier} className="glass-panel !p-4 bg-black/40 border-none space-y-3">
                        <span className="text-[9px] uppercase font-bold text-text-dim block">Tier {idx + 1} {tier.split('_')[1]}</span>

                        <div className="space-y-1">
                            <label className="text-[8px] uppercase text-text-dim opacity-50">Provider</label>
                            <select
                                value={data[tier]?.provider || "native"}
                                onChange={(e) => updateTier(id, tier, "provider", e.target.value)}
                                className="w-full bg-black/60 border border-white/10 rounded p-1.5 text-[10px] text-color-primary outline-none"
                            >
                                {PROVIDERS.map(p => <option key={p} value={p}>{p.toUpperCase()}</option>)}
                            </select>
                        </div>

                        <div className="space-y-1">
                            <label className="text-[8px] uppercase text-text-dim opacity-50">Model ID</label>
                            <Combobox
                                value={data[tier]?.model || ""}
                                onChange={(val) => updateTier(id, tier, "model", val)}
                                options={POPULAR_MODELS[data[tier]?.provider] || []}
                                placeholder="Select Model..."
                            />
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );

    if (!config) return <div className="p-10 text-center opacity-30 italic">Loading Intelligence Grid...</div>;

    return (
        <div className="space-y-8 pb-20">
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                    <Globe className="w-6 h-6 text-color-primary" />
                    <div>
                        <h2 className="text-xl font-bold uppercase tracking-widest">Sovereign Registry</h2>
                        <p className="text-[10px] text-text-dim">Tiered Intelligence Waterfall Management</p>
                    </div>
                </div>
                <div className="flex items-center gap-2">
                    <button
                        onClick={() => setIsAdding(true)}
                        className="nav-item glass-panel !p-2 flex items-center gap-2 text-xs font-bold uppercase hover:text-color-primary transition-colors"
                    >
                        <Plus className="w-4 h-4" /> Add Category
                    </button>
                    <button onClick={fetchConfig} className="nav-item glass-panel !p-2">
                        <RefreshCw className={`w-4 h-4 ${isSaving ? 'animate-spin' : ''}`} />
                    </button>
                </div>
            </div>

            {/* Provider Telemetry Dashboard */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                {telemetry && Object.entries(telemetry).map(([provider, data]) => (
                    <div key={provider} className="glass-panel !p-4 border-l-2 border-color-primary bg-white/5">
                        <div className="flex justify-between items-start mb-2">
                            <span className="text-[10px] font-bold uppercase tracking-widest text-text-dim">{provider}</span>
                            <Badge variant="outline" className="text-[8px]">{data.remaining || '??'} LEFT</Badge>
                        </div>
                        <div className="flex items-end justify-between">
                            <div className="text-xl font-mono font-bold">{(data.last_latency * 1000).toFixed(0)}<span className="text-[10px] opacity-40 ml-1">MS</span></div>
                            <div className="text-[9px] text-text-dim opacity-50 uppercase">Latency</div>
                        </div>
                        <div className="mt-3 h-1 bg-white/5 rounded-full overflow-hidden">
                            <div
                                className="h-full bg-color-primary animate-pulse"
                                style={{ width: `${Math.min(100, (data.remaining / 200) * 100)}%` }}
                            />
                        </div>
                    </div>
                ))}
                {!telemetry && (
                    <div className="col-span-full py-4 text-center opacity-30 text-[10px] uppercase font-bold tracking-widest">
                        Waiting for telemetry signals...
                    </div>
                )}
            </div>

            {error && (
                <div className="glass-panel !p-4 bg-color-danger/10 border-color-danger/20 text-color-danger flex items-center gap-3 text-xs">
                    <AlertTriangle className="w-4 h-4" />
                    {error}
                </div>
            )}

            <div className="space-y-8 stagger-entry">
                {Object.keys(config).map(catId => (
                    <CategoryCard key={catId} id={catId} data={config[catId]} />
                ))}
            </div>

            {/* Add Category Modal */}
            <Modal
                isOpen={isAdding}
                onClose={() => setIsAdding(false)}
                title="New Intelligence Category"
                className="max-w-md"
            >
                <div className="space-y-4">
                    <div>
                        <label className="text-xs uppercase font-bold text-text-dim mb-2 block">Category Identifier</label>
                        <input
                            type="text"
                            className="w-full bg-black/60 border border-white/10 rounded p-3 text-sm text-white outline-none focus:border-color-primary"
                            placeholder="e.g. creative_writing"
                            value={newCatName}
                            onChange={(e) => setNewCatName(e.target.value)}
                            autoFocus
                        />
                    </div>
                    <div className="flex justify-end gap-2 pt-4">
                        <button onClick={() => setIsAdding(false)} className="px-4 py-2 text-xs uppercase font-bold text-text-dim hover:text-white">Cancel</button>
                        <button
                            onClick={handleAddCategory}
                            disabled={!newCatName.trim()}
                            className="px-6 py-2 bg-color-primary/10 border border-color-primary/30 text-color-primary rounded text-xs uppercase font-bold hover:bg-color-primary/20 disabled:opacity-50"
                        >
                            Create Category
                        </button>
                    </div>
                </div>
            </Modal>
        </div>
    );
};
