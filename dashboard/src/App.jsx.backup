import React, { useState, useEffect } from 'react';
import {
    Bot, Layers, Terminal, Database, Shield, BarChart3, Settings, Code,
    Activity, Power, RefreshCw, Inbox, BookOpen, Cpu,
    Eye, EyeOff, Wind, Sliders, Check, X
} from 'lucide-react';
import { ModelAnalyzer } from './components/ModelAnalyzer';
import { ModelAPIChart } from './components/ModelAPIChart';
import { PipelineView } from './components/PipelineView';
import { AgentsTab } from './components/AgentsTab';
import { APICallsTab } from './components/APICallsTab';
import { MetricsTab } from './components/MetricsTab';
import { ModelsTab } from './components/ModelsTab';
import { SecretVault } from './components/SecretVault';
import { MissionControl } from './components/MissionControl'; // V4.5 New Feature
import { SovereignCockpit } from './components/SovereignCockpit'; // Port 8080 Hijack
import NeuralLinkTab from './components/NeuralLinkTab'; // V5.0 Deep Trace
import KernelMonitor from './components/KernelMonitor'; // V5.0 Matrix View
import { kernelService } from './services/kernelService';
import { Modal, Badge, Card } from './components/UIComponents';
import './App.css';

const API_BASE = `${window.location.origin}/api`;

function App() {
    const [activeTab, setActiveTab] = useState("sovereign_ide"); // Default: Sovereign IDE
    const [kernelState, setKernelState] = useState(null);
    const [lastRefreshed, setLastRefreshed] = useState(new Date());
    const [serviceLogs, setServiceLogs] = useState([]);
    const [brainData, setBrainData] = useState({
        knowledge: [], skills: [], protocols: [], artifacts: [], guardrails: {}
    });

    // V4.3 Preferences
    const [stealthMode, setStealthMode] = useState(localStorage.getItem('cortex_stealth') === 'true');
    const [reducedMotion, setReducedMotion] = useState(localStorage.getItem('cortex_motion') === 'true');
    const [cognitiveZoom, setCognitiveZoom] = useState(localStorage.getItem('cortex_zoom') || 'forensic'); // ghost, summary, forensic
    const [showPrefs, setShowPrefs] = useState(false);

    // Sidebar State
    const [isSidebarPinned, setIsSidebarPinned] = useState(true);
    const [isSidebarHovered, setIsSidebarHovered] = useState(false);

    useEffect(() => {
        document.body.classList.toggle('stealth-mode', stealthMode);
        localStorage.setItem('cortex_stealth', stealthMode);
    }, [stealthMode]);

    useEffect(() => {
        document.body.classList.toggle('reduced-motion', reducedMotion);
        localStorage.setItem('cortex_motion', reducedMotion);
    }, [reducedMotion]);

    useEffect(() => {
        localStorage.setItem('cortex_zoom', cognitiveZoom);
    }, [cognitiveZoom]);

    const fetchData = async () => {
        try {
            const responses = await Promise.all([
                fetch(`${API_BASE}/state`),      // 0
                fetch(`${API_BASE}/service`),    // 1
                fetch(`${API_BASE}/logs/stream`),// 2
                fetch(`${API_BASE}/knowledge`),  // 3
                fetch(`${API_BASE}/skills`),     // 4
                fetch(`${API_BASE}/protocols`),  // 5
                fetch(`${API_BASE}/artifacts`),  // 6
                fetch(`${API_BASE}/guardrails`)  // 7
            ]);

            const stateRes = responses[0];

            if (stateRes.ok) setKernelState(await stateRes.json());

            // Handle Stream Logs
            if (responses[2].ok) {
                const logsData = await responses[2].json();
                if (logsData.logs) setServiceLogs(logsData.logs);
            }

            // Handle Brain Data
            // Helper to safely get json or default
            const safeJson = async (res, defaultVal) => res.ok ? await res.json() : defaultVal;

            const knowledge = await safeJson(responses[3], { documents: [] });
            const skills = await safeJson(responses[4], { skills: [] });
            const protocols = await safeJson(responses[5], { protocols: [] });
            const artifacts = await safeJson(responses[6], { artifacts: [] });
            const guardrails = await safeJson(responses[7], {});

            setBrainData({
                knowledge: knowledge.documents || [],
                skills: skills.skills || [],
                protocols: protocols.protocols || [],
                artifacts: artifacts.artifacts || [],
                guardrails: guardrails
            });
            setLastRefreshed(new Date());
        } catch (error) {
            console.error('Fetch error:', error);
        }
    };

    useEffect(() => {
        fetchData();

        // Global SSE Listener - V4.3 Sovereign Uplink
        console.log("🚀 Establishing Sovereign SSE Uplink...");
        const eventSource = new EventSource(`${API_BASE}/events`); // CORRECT ENDPOINT: /api/events

        eventSource.onopen = () => {
            console.log("✅ Sovereign SSE Uplink Established.");
            setServiceLogs(prev => [...prev, "[SYSTEM] Unified SSE Channel Connected."]);
        };

        eventSource.onmessage = (event) => {
            try {
                // HOTFIX: Strip double 'data:' prefix if present (Server/Client mismatch)
                const rawData = event.data.startsWith("data: ") ? event.data.replace("data: ", "") : event.data;
                const data = JSON.parse(rawData);

                // 1. Log Stream for Service Logs Tab
                if (data.event === "log_append") {
                    setServiceLogs(prev => [data.data, ...prev].slice(0, 500));
                }

                // 2. Dispatch to Sovereign Chat Store (Global Event Bus)
                // This bridges the global SSE stream to the ChatLayout/StreamView
                window.dispatchEvent(new CustomEvent('sovereign-kernel-event', { detail: data }));

            } catch (err) {
                if (event.data.trim() && !event.data.includes("heartbeat")) console.warn("📡 non-JSON event:", event.data);
            }
        };

        eventSource.onerror = (err) => {
            console.error("⚠️ SSE connection lost.", err);
            eventSource.close();
        };

        return () => {
            console.log("🔌 Terminating SSE Uplink.");
            eventSource.close();
        };
    }, []);

    // V5.0 Neural Link Initialization
    useEffect(() => {
        const stream = kernelService.connectNeuralLink();
        return () => {
            if (stream) stream.close();
        };
    }, []);

    const [viewingFile, setViewingFile] = useState(null); // { name, content, path }

    const fetchFileContent = async (path, name) => {
        try {
            // Relative path calculation might be needed depending on API
            // For now assuming path provided by API is usable or relative to brain
            let relativePath = path;
            if (path.includes('brain')) {
                relativePath = path.split('brain')[1]; // naive split
            }
            // Better: use filename for protocols/skills as they are in known dirs

            const res = await fetch(`${API_BASE}/brain/content?path=${encodeURIComponent(relativePath || path)}`);
            const data = await res.json();
            setViewingFile({ name, content: data.content || "Error loading content." });
        } catch (e) {
            setViewingFile({ name, content: "Failed to fetch file content." });
        }
    };

    const sidebarItems = [
        { id: "sovereign_ide", label: "Sovereign IDE", icon: Code, category: "mission" }, // Project Icarus
        { id: "neural_link", label: "Neural Link", icon: Activity, category: "mission" }, // V5.0 Deep Trace
        { id: "mission_control", label: "Mission Control", icon: BarChart3, category: "mission" }, // V4.5 Primary Tab
        { id: "pipelines", label: "Operations", icon: Layers, category: "mission" },
        { id: "agents", label: "SMX Coalition", icon: Bot, category: "system" },
        { id: "models", label: "Model Grid", icon: Settings, category: "system" },
        { id: "registry", label: "Registry", icon: Database, category: "config" },
        { id: "vault", label: "Secret Vault", icon: Shield, category: "config" },
        { id: "protocols", label: "SME Protocols", icon: BookOpen, category: "registry" },
        { id: "knowledge", label: "Knowledge Base", icon: Database, category: "registry" },
        { id: "skills", label: "Skill Library", icon: Cpu, category: "registry" },
        { id: "artifacts", label: "Mission Artifacts", icon: Layers, category: "data" },
        { id: "guardrails", label: "Guardrails", icon: Shield, category: "security" },
        { id: "metrics", label: "Analytics", icon: BarChart3, category: "data" },
        { id: "service", label: "Service Logs", icon: Terminal, category: "data" },
    ];

    return (
        <div className="dashboard-wrapper">
            {/* Top HUD Header */}
            <header className="top-header">
                <div className="flex items-center gap-3">
                    <Terminal className="text-color-primary w-6 h-6 animate-pulse" />
                    <h2 className="text-xl tracking-tight">SOVEREIGN KERNEL <span className="opacity-40 font-light">V4</span></h2>
                </div>

                <div className="flex items-center gap-6">
                    <div className="quota-hud">
                        <span className="text-[10px] uppercase font-bold text-text-dim">Quota Engery</span>
                        <div className="quota-bar-bg">
                            <div className="quota-bar-fill" style={{ width: `${(kernelState?.daily_api_usage || 0) / 10}%` }}></div>
                        </div>
                        <span className="text-xs font-mono">{kernelState?.daily_api_usage || 0}/1000</span>
                    </div>

                    <div className="system-status">
                        <div className="status-dot"></div>
                        <span className="text-color-primary font-mono text-xs uppercase">Kernel Online</span>
                    </div>

                    <div className="flex gap-2 border-l border-white/10 pl-4 ml-2">
                        <button onClick={() => setShowPrefs(true)} className="nav-item glass-panel !p-2">
                            <Sliders className="w-4 h-4" />
                        </button>

                        <button className="nav-item glass-panel !p-2">
                            <Power className="w-4 h-4 text-color-danger" />
                        </button>

                        <button onClick={fetchData} className="nav-item glass-panel !p-2">
                            <RefreshCw className="w-4 h-4" />
                        </button>
                    </div>
                </div>
            </header>

            <div className="dashboard-container relative">
                {/* Obsidian Sidebar */}
                <aside
                    className={`
                        glass-panel transition-all duration-300 ease-out z-50 flex flex-col relative w-20
                        backdrop-blur-md border-r border-white/5
                    `}
                >
                    <div className="flex-1 flex flex-col items-center py-6 gap-4 overflow-y-auto no-scrollbar">
                        {/* Logo / Home */}
                        <div className="mb-6">
                            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-color-primary to-color-secondary flex items-center justify-center shadow-[0_0_20px_rgba(0,243,255,0.3)]">
                                <Bot className="w-6 h-6 text-white" />
                            </div>
                        </div>

                        {sidebarItems.map((item) => (
                            <button
                                key={item.id}
                                onClick={() => setActiveTab(item.id)}
                                className={`
                                    w-12 h-12 rounded-xl flex items-center justify-center transition-all duration-200 group relative
                                    ${activeTab === item.id
                                        ? 'bg-white/10 text-color-primary shadow-[0_0_15px_rgba(0,243,255,0.1)]'
                                        : 'text-white/40 hover:text-white hover:bg-white/5'}
                                `}
                            >
                                <item.icon className={`w-5 h-5 ${activeTab === item.id ? 'animate-pulse-slow' : ''}`} />

                                {/* Tooltip */}
                                <div className="absolute left-14 px-3 py-1 bg-black/80 backdrop-blur-md border border-white/10 rounded-md text-[10px] uppercase font-bold tracking-widest text-white opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none whitespace-nowrap z-[100]">
                                    {item.label}
                                </div>
                            </button>
                        ))}
                    </div>

                    <div className="p-4 flex flex-col gap-4 items-center">
                        <div className="w-8 h-8 rounded-full bg-white/5 flex items-center justify-center border border-white/10">
                            <Settings className="w-4 h-4 text-white/40" />
                        </div>
                    </div>
                </aside>

                {/* Main Deployment HUD */}
                <main className="main-hud flex-1 min-w-0 transition-all duration-300">
                    {activeTab === "sovereign_ide" && (
                        <div className="h-full animate-entry overflow-hidden">
                            <SovereignCockpit
                                kernelState={kernelState}
                            />
                        </div>
                    )}

                    {activeTab === "neural_link" && (
                        <div className="h-full animate-entry overflow-hidden relative">
                            {/* Optional Matrix Overlay */}
                            <div className="absolute top-4 right-4 z-50 opacity-20 hover:opacity-100 transition-opacity">
                                <Badge variant="outline" className="font-mono text-[10px]">KERNEL MON_V5</Badge>
                            </div>
                            <NeuralLinkTab />
                        </div>
                    )}

                    {activeTab === "mission_control" && (
                        <div className="h-full animate-entry">
                            <MissionControl kernelState={kernelState} brainData={brainData} />
                        </div>
                    )}

                    {activeTab === "pipelines" && (
                        <div className="space-y-6 animate-entry">
                            <PipelineView state={kernelState?.workflow_state} cognitiveZoom={cognitiveZoom} />
                        </div>
                    )}

                    {activeTab === "agents" && (
                        <div className="animate-entry">
                            <AgentsTab refreshTrigger={lastRefreshed} />
                        </div>
                    )}

                    {activeTab === "models" && (
                        <div className="space-y-10 animate-entry">
                            <ModelAPIChart lastRefreshed={lastRefreshed} />
                            <ModelAnalyzer lastRefreshed={lastRefreshed} />
                        </div>
                    )}

                    {activeTab === "registry" && (
                        <div className="animate-entry">
                            <ModelsTab />
                        </div>
                    )}

                    {activeTab === "vault" && (
                        <div className="animate-entry">
                            <SecretVault />
                        </div>
                    )}

                    {activeTab === "metrics" && (
                        <div className="animate-entry">
                            <MetricsTab />
                        </div>
                    )}

                    {activeTab === "knowledge" && (
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 stagger-entry">
                            {brainData.knowledge.map((doc, i) => (
                                <div
                                    key={i}
                                    className="glass-panel p-4 flex items-center gap-3 hover:bg-white/5 cursor-pointer"
                                    onClick={() => fetchFileContent(`standards/${doc.name}`, doc.name)}
                                >
                                    <BookOpen className="w-5 h-5 text-color-primary" />
                                    <div>
                                        <div className="text-xs font-bold uppercase">{doc.name}</div>
                                        <div className="text-[10px] text-text-dim opacity-60">Standard Operating Procedure</div>
                                    </div>
                                </div>
                            ))}
                            {brainData.knowledge.length === 0 && <div className="p-8 text-center text-text-dim opacity-50 col-span-full">No Knowledge Standards Found</div>}
                        </div>
                    )}

                    {activeTab === "skills" && (
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 stagger-entry">
                            {brainData.skills.length === 0 ? (
                                <div className="col-span-full flex flex-col items-center justify-center p-12 glass-panel border-dashed border-white/10 opacity-50">
                                    <Cpu className="w-12 h-12 mb-4 text-text-dim" />
                                    <h3 className="text-sm font-bold uppercase tracking-widest text-text-dim">No Skills Loaded</h3>
                                    <p className="text-xs mt-2 text-center">The skill registry is currently empty.</p>
                                </div>
                            ) : (
                                brainData.skills.map((skill, i) => (
                                    <div key={i} className="glass-panel p-4 border-l-2 border-color-secondary flex items-center justify-between">
                                        <div className="flex items-center gap-3">
                                            <Cpu className="w-5 h-5 text-color-secondary" />
                                            <div className="text-xs font-mono font-bold">{skill.name}</div>
                                        </div>
                                        <Badge variant="outline">ACTIVE</Badge>
                                    </div>
                                ))
                            )}
                        </div>
                    )}

                    {activeTab === "protocols" && (
                        <div className="space-y-4 stagger-entry">
                            {brainData.protocols.length === 0 ? (
                                <div className="flex flex-col items-center justify-center p-12 glass-panel border-dashed border-white/10 opacity-50">
                                    <BookOpen className="w-12 h-12 mb-4 text-text-dim" />
                                    <h3 className="text-sm font-bold uppercase tracking-widest text-text-dim">No Protocols Active</h3>
                                    <p className="text-xs mt-2 text-center">SME Protocols have not been initialized.</p>
                                </div>
                            ) : (
                                brainData.protocols.map((proto, i) => (
                                    <div key={i} className="glass-panel p-4 flex items-center justify-between hover:bg-white/5">
                                        <div className="flex items-center gap-4">
                                            <Shield className="w-5 h-5 text-color-warning" />
                                            <div>
                                                <div className="text-sm font-bold uppercase tracking-widest">{proto.name}</div>
                                                <div className="text-[10px] font-mono text-text-dim">{proto.filename}</div>
                                            </div>
                                        </div>
                                        <button
                                            onClick={() => fetchFileContent(`protocols/${proto.filename}`, proto.name)}
                                            className="text-[10px] bg-white/10 px-3 py-1 rounded hover:bg-color-primary/20 hover:text-color-primary transition-colors"
                                        >
                                            VIEW PROTOCOL
                                        </button>
                                    </div>
                                ))
                            )}
                        </div>
                    )}

                    {activeTab === "artifacts" && (
                        <div className="space-y-2 stagger-entry">
                            {brainData.artifacts.length === 0 ? (
                                <div className="flex flex-col items-center justify-center p-12 glass-panel border-dashed border-white/10 opacity-50">
                                    <Layers className="w-12 h-12 mb-4 text-text-dim" />
                                    <h3 className="text-sm font-bold uppercase tracking-widest text-text-dim">No Mission Artifacts</h3>
                                    <p className="text-xs mt-2 text-center">Artifacts generated during missions will appear here.</p>
                                </div>
                            ) : (
                                brainData.artifacts.map((art, i) => (
                                    <div key={i} className="glass-panel p-3 flex items-center justify-between border-l-2 border-color-success/50">
                                        <div className="flex items-center gap-3">
                                            <Layers className="w-4 h-4 text-color-success" />
                                            <span className="text-xs font-mono">{art.name}</span>
                                        </div>
                                        <span className="text-[10px] text-text-dim">{(art.size / 1024).toFixed(1)} KB</span>
                                    </div>
                                ))
                            )}
                        </div>
                    )}

                    {activeTab === "service" && (
                        <div className="glass-panel p-0 h-full font-mono text-xs flex flex-col overflow-hidden animate-entry bg-[#050510]">
                            <div className="flex items-center justify-between p-3 border-b border-white/10 bg-white/5">
                                <div className="flex items-center gap-2">
                                    <Terminal className="w-4 h-4 text-color-primary" />
                                    <span className="text-color-primary uppercase font-bold tracking-widest">Sovereign Kernel Trace</span>
                                </div>
                                <div className="flex items-center gap-2">
                                    <div className="w-2 h-2 rounded-full bg-color-success animate-pulse" />
                                    <span className="text-[10px] text-color-success">UPLINK ESTABLISHED</span>
                                </div>
                            </div>
                            <div className="flex-1 overflow-y-auto p-4 space-y-1 font-mono text-[11px]" id="terminal-window">
                                <div className="text-text-dim opacity-50 mb-4">
                                    {'>'} KERNEL_INIT_SEQUENCE<br />
                                    {'>'} LOADING_MODULES... [OK]<br />
                                    {'>'} CONNECTING_TO_NEURAL_GRID... [OK]<br />
                                    {'>'} LISTENING_FOR_EVENTS...
                                </div>
                                {serviceLogs.length === 0 ? (
                                    <div className="text-text-dim opacity-30 italic pl-2">Waiting for kernel signals...</div>
                                ) : (
                                    serviceLogs.map((log, i) => {
                                        // Attempt to parse structured logs if they come as strings
                                        let content = log;
                                        let type = "INFO";
                                        if (typeof log === 'string') {
                                            if (log.includes("ERROR") || log.includes("Failure")) type = "ERROR";
                                            else if (log.includes("WARNING")) type = "WARN";
                                            else if (log.includes("Success")) type = "SUCCESS";
                                        }

                                        const colorClass =
                                            type === "ERROR" ? "text-color-danger" :
                                                type === "WARN" ? "text-yellow-400" :
                                                    type === "SUCCESS" ? "text-color-success" : "text-text-bright";

                                        return (
                                            <div key={i} className="flex gap-3 hover:bg-white/5 p-0.5 rounded px-2 transition-colors">
                                                <span className={`${colorClass} break-all`}>{content}</span>
                                            </div>
                                        );
                                    })
                                )}
                                <div className="h-4" /> {/* Spacer */}
                            </div>
                        </div>
                    )}

                    {activeTab === "guardrails" && (
                        <div className="space-y-6 animate-entry">
                            <div className="glass-panel p-6 bg-color-danger/5 border-color-danger/20 flex items-center justify-between">
                                <div className="flex items-center gap-4">
                                    <Shield className="w-8 h-8 text-color-danger" />
                                    <div>
                                        <h3 className="text-lg font-bold uppercase tracking-widest text-color-danger">Active Intelligence Shield</h3>
                                        <p className="text-xs text-text-dim">Security Level: {brainData.guardrails.security_level?.toUpperCase()}</p>
                                    </div>
                                </div>
                                <div className="text-right">
                                    <div className="text-2xl font-bold">{brainData.guardrails.laws?.length || 0}</div>
                                    <div className="text-[10px] uppercase tracking-widest opacity-60">Active Laws</div>
                                </div>
                            </div>

                            <div className="space-y-3">
                                {brainData.guardrails.laws?.map((law, i) => (
                                    <div key={i} className="glass-panel p-4 flex gap-4 items-start">
                                        <span className="text-color-danger font-mono font-bold text-lg">0{i + 1}</span>
                                        <p className="text-sm leading-relaxed opacity-80">{law}</p>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                </main>
            </div>

            <footer className="h-6 flex items-center justify-between px-6 bg-[#050505] border-t border-white/5 text-[9px] text-text-dim uppercase tracking-widest leading-none">
                <div className="flex gap-4">
                    <span>Agentic Cortex Metamorphosis Mode</span>
                    {stealthMode && <span className="text-color-primary">STEALTH ACTIVE</span>}
                    {cognitiveZoom !== 'forensic' && <span className="text-color-secondary">ZOOM: {cognitiveZoom.toUpperCase()}</span>}
                </div>
                <span>Sovereign ID: 1910f067-8e9d-4d65-825b-3112e91d0493</span>
                <span>Dubai, UAE | UTC+4</span>
            </footer>

            {/* File Viewer Modal */}
            <Modal
                isOpen={!!viewingFile}
                onClose={() => setViewingFile(null)}
                title={viewingFile?.name || "File Viewer"}
                className="max-w-4xl h-[80vh]"
            >
                <div className="bg-black/50 p-4 rounded border border-white/5 font-mono text-xs whitespace-pre-wrap overflow-y-auto h-full text-text-dim">
                    {viewingFile?.content}
                </div>
            </Modal>

            {/* Preferences Modal */}
            <Modal
                isOpen={showPrefs}
                onClose={() => setShowPrefs(false)}
                title="Sovereign HUD Preferences"
                className="max-w-xl"
            >
                <div className="space-y-8 py-4">
                    <div className="flex items-center justify-between glass-panel !p-4 bg-white/5 border-none">
                        <div className="flex items-center gap-3">
                            <EyeOff className="w-5 h-5 text-color-primary" />
                            <div>
                                <h4 className="text-sm font-bold uppercase tracking-widest">Stealth Mode</h4>
                                <p className="text-[10px] text-text-dim">Reduced glow and high-contrast obsidian palette</p>
                            </div>
                        </div>
                        <button
                            onClick={() => setStealthMode(!stealthMode)}
                            className={`p-1 w-12 rounded-full transition-colors ${stealthMode ? 'bg-color-primary' : 'bg-white/10'}`}
                        >
                            <div className={`w-4 h-4 bg-white rounded-full transition-transform ${stealthMode ? 'translate-x-6' : 'translate-x-1'}`} />
                        </button>
                    </div>

                    <div className="flex items-center justify-between glass-panel !p-4 bg-white/5 border-none">
                        <div className="flex items-center gap-3">
                            <Wind className="w-5 h-5 text-color-secondary" />
                            <div>
                                <h4 className="text-sm font-bold uppercase tracking-widest">Reduced Motion</h4>
                                <p className="text-[10px] text-text-dim">Disable animations for maximum performance</p>
                            </div>
                        </div>
                        <button
                            onClick={() => setReducedMotion(!reducedMotion)}
                            className={`p-1 w-12 rounded-full transition-colors ${reducedMotion ? 'bg-color-secondary' : 'bg-white/10'}`}
                        >
                            <div className={`w-4 h-4 bg-white rounded-full transition-transform ${reducedMotion ? 'translate-x-6' : 'translate-x-1'}`} />
                        </button>
                    </div>

                    <div>
                        <div className="flex items-center gap-3 mb-4">
                            <Sliders className="w-5 h-5 text-color-success" />
                            <h4 className="text-sm font-bold uppercase tracking-widest">Cognitive Zoom (Think-Stream)</h4>
                        </div>
                        <div className="grid grid-cols-3 gap-2">
                            {['ghost', 'summary', 'forensic'].map(mode => (
                                <button
                                    key={mode}
                                    onClick={() => setCognitiveZoom(mode)}
                                    className={`glass-panel !p-4 text-center transition-all ${cognitiveZoom === mode ? 'border-color-primary bg-color-primary/10' : 'bg-white/5'}`}
                                >
                                    <span className="text-[10px] uppercase font-bold tracking-widest block">{mode}</span>
                                    {cognitiveZoom === mode && <Check className="w-3 h-3 mx-auto mt-2 text-color-primary" />}
                                </button>
                            ))}
                        </div>
                    </div>
                </div>
            </Modal>
        </div>
    );
}

export default App;
