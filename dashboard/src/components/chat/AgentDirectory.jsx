import React from 'react';
import { useChatStore, chatStore } from '../../lib/sovereign/store';
import { Layers, Zap, Shield, Brain, Cpu, CheckCircle2 } from 'lucide-react';
import { Badge } from '../UIComponents';

const agents = [
    { id: "Executive", icon: Brain, role: "Orchestrator", desc: "Strategy & Planning" },
    { id: "Architect", icon: Layers, role: "Design", desc: "System Architecture" },
    { id: "Coder", icon: Zap, role: "Implementation", desc: "Full-Stack Engineering" },
    { id: "Validator", icon: Shield, role: "QA/Security", desc: "Testing & Auditing" },
    { id: "Researcher", icon: Cpu, role: "Analysis", desc: "Data & Documentation" }
];

export const AgentDirectory = () => {
    const { activeAgent } = useChatStore();

    const handleSelect = (agentId) => {
        chatStore.setState({ activeAgent: agentId });
    };

    return (
        <div className="p-4 grid grid-cols-1 gap-2">
            <h3 className="text-[10px] uppercase font-bold text-text-dim tracking-widest mb-2 pl-1">SME Coalition Active</h3>

            {agents.map(agent => (
                <div
                    key={agent.id}
                    onClick={() => handleSelect(agent.id)}
                    className={`flex items-center gap-3 p-3 rounded-lg border transition-all cursor-pointer group
                        ${activeAgent === agent.id
                            ? 'bg-color-primary/10 border-color-primary/30'
                            : 'bg-white/5 border-white/5 hover:bg-white/10 hover:border-white/10'}
                    `}
                >
                    <div className={`p-2 rounded-md ${activeAgent === agent.id ? 'bg-color-primary/20 text-color-primary' : 'bg-black/40 text-text-dim group-hover:text-white'}`}>
                        <agent.icon className="w-4 h-4" />
                    </div>

                    <div className="flex-1">
                        <div className="flex items-center justify-between">
                            <span className={`text-xs font-bold ${activeAgent === agent.id ? 'text-white' : 'text-text-dim group-hover:text-white'}`}>
                                {agent.id}
                            </span>
                            {activeAgent === agent.id && <CheckCircle2 className="w-3 h-3 text-color-primary" />}
                        </div>
                        <span className="text-[9px] text-text-dim opacity-60 block">{agent.desc}</span>
                    </div>
                </div>
            ))}
        </div>
    );
};
