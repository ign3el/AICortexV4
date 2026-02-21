import React from 'react';
import { useChatStore } from '../stores/appStore';
import { Bot, Zap } from 'lucide-react';

export function AgentDirectory() {
    const { modelsConfig, agents, setForcedAgent, forcedAgent } = useChatStore();

    if (!modelsConfig) {
        return (
            <div className="glass-panel p-4 h-full">
                <div className="text-center text-sovereign-text-dim">
                    Loading agents...
                </div>
            </div>
        );
    }

    const categories = Object.entries(modelsConfig).filter(([key]) => key !== 'default');

    const handleForceAgent = (agentName) => {
        setForcedAgent(forcedAgent === agentName ? null : agentName);
    };

    return (
        <div className="glass-panel p-4 h-full overflow-y-auto">
            <div className="flex items-center gap-2 mb-4">
                <Bot className="w-5 h-5 text-sovereign-cyan" />
                <h2 className="text-lg font-bold">Available Agents</h2>
            </div>

            <div className="space-y-4">
                {categories.map(([category, config]) => (
                    <div key={category}>
                        <h3 className="text-sm font-semibold text-sovereign-text-dim uppercase mb-2">
                            {category.replace(/_/g, ' ')} ({config.agents.length})
                        </h3>

                        <div className="space-y-2">
                            {config.agents.map((agent) => (
                                <div
                                    key={agent}
                                    className={`p-3 rounded-lg border transition-all ${forcedAgent === agent
                                            ? 'border-sovereign-cyan bg-sovereign-cyan/10'
                                            : 'border-sovereign-border hover:border-sovereign-cyan/50'
                                        }`}
                                >
                                    <div className="flex items-center justify-between mb-1">
                                        <span className="font-medium text-sm capitalize">
                                            {agent.replace(/_/g, ' ')}
                                        </span>
                                        {agent === 'coder' && (
                                            <Zap className="w-4 h-4 text-yellow-500" title="Can write files" />
                                        )}
                                    </div>

                                    <div className="text-xs text-sovereign-text-dim mb-2">
                                        {config.tier1_primary.model.split('/').pop()}
                                    </div>

                                    <button
                                        onClick={() => handleForceAgent(agent)}
                                        className={`w-full text-xs py-1 px-2 rounded transition-colors ${forcedAgent === agent
                                                ? 'bg-sovereign-cyan text-white'
                                                : 'bg-sovereign-panel-light hover:bg-sovereign-border'
                                            }`}
                                    >
                                        {forcedAgent === agent ? 'âœ“ Forced' : 'âš¡ Force Use'}
                                    </button>
                                </div>
                            ))}
                        </div>
                    </div>
                ))}
            </div>

            {forcedAgent && (
                <div className="mt-4 p-3 bg-sovereign-cyan/10 border border-sovereign-cyan rounded-lg">
                    <div className="text-sm font-medium text-sovereign-cyan mb-1">
                        ðŸŽ¯ Forcing Agent
                    </div>
                    <div className="text-xs text-sovereign-text-dim">
                        Next request will use: <span className="font-medium capitalize">
                            {forcedAgent.replace(/_/g, ' ')}
                        </span>
                    </div>
                </div>
            )}
        </div>
    );
}
