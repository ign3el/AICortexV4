import React, { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
    Send, Brain, Zap, Clock, Shield,
    ChevronDown, AlertTriangle, CheckCircle2,
    Plus, X, SlidersHorizontal, Code, Activity, Cpu, Globe, Layers
} from 'lucide-react';

export const Commander = ({ kernelState }) => {
    const [input, setInput] = useState("");
    const [messages, setMessages] = useState([
        {
            id: 'init',
            role: 'assistant',
            content: 'Systems Online. I am the Sovereign Executive. How shall we proceed with the Icarus transformation?',
            reasoning: 'Kernel V4.3 Sovereign detected. Integrity checks passed.',
            timestamp: new Date().toISOString()
        }
    ]);
    const [isThinking, setIsThinking] = useState(false);
    const [activeTier, setActiveTier] = useState('Tier 1');
    const [activeAgents, setActiveAgents] = useState(['Architect', 'Coder', 'Validator']);
    const [currentThoughts, setCurrentThoughts] = useState([]); // Real-time sub-agent thoughts
    const [lastSummary, setLastSummary] = useState(null);

    const messagesEndRef = useRef(null);
    const eventSourceRef = useRef(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    };

    useEffect(scrollToBottom, [messages, currentThoughts, isThinking]);

    const handleNewChat = () => {
        setMessages([{
            id: Date.now(),
            role: 'assistant',
            content: 'Initialized new communication thread. Monitoring Kernel V4.3 state.',
            reasoning: 'Memory buffers flushed. Awaiting new prime directive.',
            timestamp: new Date().toISOString()
        }]);
        setCurrentThoughts([]);
    };

    const handleSend = async (e) => {
        if (e) e.preventDefault();
        if (!input.trim()) return;

        const userMsg = {
            id: Date.now(),
            role: 'user',
            content: input,
            timestamp: new Date().toISOString()
        };

        setMessages(prev => [...prev, userMsg]);
        setInput("");
        setIsThinking(true);
        setCurrentThoughts([]);

        try {
            // 1. Kickoff Agent
            const res = await fetch(`${window.location.origin}/run/agent`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    agent_name: "Executive",
                    task: input,
                    context: {
                        source: "sovereign_cockpit",
                        async_mode: true,
                        model_tier: activeTier,
                        active_agents: activeAgents
                    }
                })
            });

            if (!res.ok) throw new Error("Executive Unreachable");
            const data = await res.json();
            const executionId = data.execution_id;

            // 2. Establish SSE Link for RECURSIVE TELEMETRY
            if (eventSourceRef.current) eventSourceRef.current.close();

            const eventSource = new EventSource(`${window.location.origin}/stream?execution_id=${executionId}`);
            eventSourceRef.current = eventSource;

            eventSource.onmessage = (event) => {
                if (!event.data || event.data.includes("heartbeat")) return;

                try {
                    const eventData = JSON.parse(event.data);
                    const payload = eventData.payload || {};
                    const evName = payload.event;

                    if (evName === "TODO_CREATED" || evName === "TODO_UPDATED") {
                        const d = payload.data || {};
                        const agent = payload.agent_name || d.agent_name || "System";
                        const text = d.todo_text || d.status || "Acknowledged";
                        const status = d.status || "thinking";

                        setCurrentThoughts(prev => {
                            const todoId = d.todo_id || payload.todo_id;
                            if (!todoId) return prev;
                            const existing = prev.findIndex(t => t.id === todoId);
                            if (existing !== -1) {
                                const next = [...prev];
                                next[existing] = { ...next[existing], status, text };
                                return next;
                            }
                            return [...prev, { id: todoId, agent, text, status }];
                        });
                    } else if (evName === "SOVEREIGN_ANNOUNCEMENT" || evName === "SOVEREIGN_SUMMARY") {
                        const d = payload.data || {};
                        const text = d.text || payload.text;
                        if (text) {
                            if (evName === "SOVEREIGN_SUMMARY") setLastSummary(text);
                            setCurrentThoughts(prev => [
                                ...prev,
                                { id: Date.now() + Math.random(), agent: "Sovereign", text: evName === "SOVEREIGN_SUMMARY" ? "Synthesizing Plan..." : "Brainstorming...", status: "success" }
                            ]);
                        }
                    } else if (evName === "AGENT_COMPLETED") {
                        const d = payload.data || {};
                        const result = d.result || payload.result || {};
                        const resData = result.data || {};
                        setIsThinking(false);
                        eventSource.close();

                        const mainContent = lastSummary || result.sovereign_summary || resData.sovereign_summary || resData.sovereign_reasoning || result.message || "Operation complete.";

                        setMessages(prev => [...prev, {
                            id: Date.now(),
                            role: 'assistant',
                            content: mainContent,
                            reasoning: currentThoughts.map(t => `[${t.agent}] ${t.text}`).join('\n'),
                            timestamp: new Date().toISOString(),
                            metadata: result.metadata || {}
                        }]);
                        setCurrentThoughts([]);
                        setLastSummary(null);
                    }
                } catch (err) {
                    console.warn("Telemetry Parse Error", err);
                }
            };

            eventSource.onerror = () => {
                setIsThinking(false);
                eventSource.close();
            };

        } catch (err) {
            setIsThinking(false);
            setMessages(prev => [...prev, {
                id: Date.now(),
                role: 'system',
                content: `Error: ${err.message}`,
                timestamp: new Date().toISOString()
            }]);
        }
    };

    return (
        <div className="flex flex-col h-full bg-transparent relative overflow-hidden font-sans">
            {/* 1. INTELLIGENCE REACTOR (MODEL CONTROLS) */}
            <div className="p-4 border-b border-white/5 bg-gradient-to-b from-white/5 to-transparent">
                <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-2">
                        <Shield className="w-3 h-3 text-color-primary animate-pulse" />
                        <span className="text-[9px] font-black uppercase tracking-[0.2em] text-white/60">Intel Reactor</span>
                    </div>
                </div>

                <div className="grid grid-cols-2 gap-2 p-1 bg-black/40 rounded-lg border border-white/5">
                    {['Tier 1', 'Tier 2'].map(tier => (
                        <button
                            key={tier}
                            onClick={() => setActiveTier(tier)}
                            className={`py-1.5 text-[9px] font-bold uppercase tracking-widest rounded-md transition-all ${activeTier === tier
                                ? 'bg-color-primary/10 text-color-primary border border-color-primary/30 shadow-[0_0_15px_rgba(0,243,255,0.1)]'
                                : 'text-white/30 hover:text-white'
                                }`}
                        >
                            {tier}
                        </button>
                    ))}
                </div>
            </div>

            {/* 2. SME COALITION (AGENT STATUS) */}
            <div className="p-4 border-b border-white/5">
                <div className="flex justify-between gap-2">
                    {['Architect', 'Coder', 'Validator'].map(agent => (
                        <div
                            key={agent}
                            onClick={() => setActiveAgents(prev => prev.includes(agent) ? prev.filter(a => a !== agent) : [...prev, agent])}
                            className={`flex-1 flex flex-col items-center p-2 rounded-xl border transition-all cursor-pointer ${activeAgents.includes(agent)
                                ? 'bg-gradient-to-br from-color-secondary/10 to-transparent border-color-secondary/30 text-white'
                                : 'bg-white/5 border-transparent opacity-20 grayscale'
                                }`}
                        >
                            {agent === 'Architect' && <Layers className="w-3.5 h-3.5 mb-1.5 text-color-secondary" />}
                            {agent === 'Coder' && <Zap className="w-3.5 h-3.5 mb-1.5 text-color-secondary" />}
                            {agent === 'Validator' && <Shield className="w-3.5 h-3.5 mb-1.5 text-color-secondary" />}
                            <span className="text-[7px] font-bold uppercase tracking-widest">{agent}</span>
                        </div>
                    ))}
                </div>
            </div>

            {/* 3. MESSAGES AREA */}
            <div className="flex-1 overflow-y-auto p-4 space-y-6 scrollbar-none relative">
                {messages.map((msg) => (
                    <motion.div
                        key={msg.id}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
                    >
                        {msg.reasoning && (
                            <div className="mb-3 w-full max-w-[90%]">
                                <details className="group">
                                    <summary className="list-none cursor-pointer">
                                        <div className="reasoning-badge hover:scale-105 transition-transform bg-white/5 border-white/10 px-3 py-1 rounded-full text-[9px] flex items-center gap-2">
                                            <Brain className="w-3 h-3 text-color-secondary" />
                                            <span className="uppercase tracking-widest font-black opacity-60">Forensic Trace</span>
                                            <ChevronDown className="w-3 h-3 group-open:rotate-180 transition-transform opacity-40 ml-auto" />
                                        </div>
                                    </summary>
                                    <div className="mt-3 p-4 bg-black/40 border-l-2 border-color-secondary/50 rounded-xl text-[10px] text-text-dim leading-relaxed font-mono whitespace-pre-wrap backdrop-blur-md">
                                        {msg.reasoning}
                                    </div>
                                </details>
                            </div>
                        )}

                        <div className={`
                            max-w-[85%] p-4 rounded-2xl text-[13px] relative overflow-hidden group shadow-xl
                            ${msg.role === 'user'
                                ? 'sovereign-bubble-user text-white rounded-tr-none ml-6'
                                : msg.role === 'system'
                                    ? 'bg-color-danger/10 text-color-danger border border-color-danger/30 rounded-lg w-full'
                                    : 'sovereign-bubble-agent text-white/90 rounded-tl-none mr-6'}
                        `}>
                            {msg.role === 'assistant' && <div className="absolute inset-0 bg-gradient-to-br from-white/5 to-transparent pointer-events-none" />}
                            <div className="relative z-10 whitespace-pre-wrap leading-relaxed">{msg.content}</div>
                        </div>

                        <span className="text-[8px] mt-2 opacity-20 font-black tracking-widest uppercase flex items-center gap-2 ml-1">
                            {new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                            {msg.role === 'assistant' && <div className="w-1 h-1 bg-color-primary rounded-full animate-pulse" />}
                        </span>
                    </motion.div>
                ))}

                {/* REAL-TIME THOUGHTS (RECURSIVE TELEMETRY) */}
                {(isThinking || currentThoughts.length > 0) && (
                    <div className="flex flex-col items-start w-full space-y-3">
                        <div className="flex items-center gap-2 text-[9px] font-black text-color-primary uppercase tracking-[0.2em] mb-1 animate-pulse">
                            <Activity className="w-3 h-3" /> Live Neuro-Link
                        </div>

                        {currentThoughts.map((thought, i) => (
                            <motion.div
                                key={thought.id}
                                initial={{ opacity: 0, x: -10 }}
                                animate={{ opacity: 1, x: 0 }}
                                className="flex items-center gap-3 bg-white/5 border border-white/5 px-3 py-2 rounded-lg w-[90%] backdrop-blur-sm"
                            >
                                <div className={`w-1.5 h-1.5 rounded-full ${thought.status === 'success' ? 'bg-color-success' : 'bg-color-primary animate-pulse shadow-[0_0_8px_#00f3ff]'}`} />
                                <span className="text-[8px] font-black uppercase text-text-dim opacity-40 min-w-[60px]">{thought.agent}</span>
                                <span className="text-[10px] text-white/60 font-mono truncate">{thought.text}</span>
                            </motion.div>
                        ))}

                        {isThinking && currentThoughts.length === 0 && (
                            <div className="sovereign-bubble-agent p-4 rounded-2xl rounded-tl-none flex gap-1.5 items-center bg-white/5 border border-white/10 ml-1">
                                <div className="w-1.5 h-1.5 bg-color-primary rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                                <div className="w-1.5 h-1.5 bg-color-primary rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                                <div className="w-1.5 h-1.5 bg-color-primary rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                            </div>
                        )}
                    </div>
                )}

                <div ref={messagesEndRef} />
            </div>

            {/* 4. COMMAND INPUT AREA */}
            <div className="p-6 bg-[#050510]/60 backdrop-blur-xl border-t border-white/5">
                <form
                    onSubmit={handleSend}
                    className="relative flex items-center bg-black/80 rounded-xl border border-white/10 focus-within:border-color-primary/40 transition-all p-1.5 shadow-2xl"
                >
                    <div className="pl-3 pr-1 text-white/20">
                        <Cpu className="w-4 h-4" />
                    </div>
                    <input
                        type="text"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        placeholder="Command the Coalition..."
                        className="flex-1 bg-transparent border-none focus:ring-0 text-[13px] px-3 py-2 text-white placeholder:text-white/5"
                    />
                    <button
                        type="submit"
                        className="px-4 py-2 rounded-lg bg-color-primary/10 text-color-primary hover:bg-color-primary hover:text-black transition-all text-[9px] font-black uppercase tracking-widest border border-color-primary/20"
                    >
                        Execute
                    </button>
                </form>

                <div className="mt-4 flex items-center justify-between px-2 select-none">
                    <div className="flex items-center gap-1.5 grayscale opacity-20">
                        <Globe className="w-2.5 h-2.5 text-white" />
                        <span className="text-[8px] font-black uppercase tracking-[0.1em] text-white">Quantum Link</span>
                    </div>
                    <div className="flex gap-2">
                        {['Files', 'Web', 'Kernel'].map(s => (
                            <div key={s} className="flex items-center gap-1.5 px-2 py-0.5 bg-white/5 rounded border border-white/5">
                                <div className="w-1 h-1 rounded-full bg-color-success/50" />
                                <span className="text-[7px] font-bold text-white/20 uppercase">{s}</span>
                            </div>
                        ))}
                    </div>
                </div>
            </div>
        </div>
    );
};
