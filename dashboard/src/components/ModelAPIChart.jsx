import React, { useState, useEffect } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { Card } from './UIComponents';

const API_BASE = `${window.location.origin}/api`;

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899'];

export const ModelAPIChart = ({ lastRefreshed }) => {
    const [modelData, setModelData] = useState([]);
    const [chartType, setChartType] = useState('bar'); // 'bar' or 'pie'

    useEffect(() => {
        fetchModelAPIData();
    }, [lastRefreshed]);

    const fetchModelAPIData = async () => {
        try {
            const response = await fetch(`${API_BASE}/models`);
            const data = await response.json();

            // Transform agent_model_stats into chart data
            const agentModelStats = data.agent_model_stats || {};
            const modelCounts = {};

            // Aggregate API calls per model across all agents
            Object.entries(agentModelStats).forEach(([agent, models]) => {
                Object.entries(models).forEach(([model, stats]) => {
                    if (!modelCounts[model]) {
                        modelCounts[model] = {
                            model: model,
                            calls: 0,
                            tokens: 0,
                            agents: []
                        };
                    }
                    modelCounts[model].calls += stats.calls;
                    modelCounts[model].tokens += stats.tokens;
                    modelCounts[model].agents.push({
                        agent: agent,
                        calls: stats.calls
                    });
                });
            });

            // Convert to array and sort by call count
            const chartData = Object.values(modelCounts)
                .sort((a, b) => b.calls - a.calls);

            setModelData(chartData);
        } catch (error) {
            console.error('Failed to fetch model API data:', error);
        }
    };

    const CustomTooltip = ({ active, payload }) => {
        if (active && payload && payload.length) {
            const data = payload[0].payload;
            return (
                <div className="glass-panel !p-3 !bg-black/95 !border-color-primary/30 shadow-2xl backdrop-blur-xl">
                    <p className="font-bold text-sm mb-2 text-color-primary flex items-center gap-2">
                        <span className="w-2 h-2 rounded-full bg-color-primary animate-pulse"></span>
                        {data.model}
                    </p>
                    <p className="text-xs text-text-dim">
                        Total API Calls: <span className="font-bold text-white">{data.calls.toLocaleString()}</span>
                    </p>
                    <p className="text-xs text-text-dim">
                        Total Tokens: <span className="font-bold text-white">{data.tokens.toLocaleString()}</span>
                    </p>
                    {data.agents && data.agents.length > 0 && (
                        <div className="mt-2 pt-2 border-t border-white/10">
                            <p className="text-[10px] uppercase font-bold text-text-dim mb-1">By Agent:</p>
                            {data.agents.slice(0, 5).map((agent, idx) => (
                                <p key={idx} className="text-[10px] text-text-dim flex justify-between">
                                    <span>{agent.agent}</span>
                                    <span className="text-white font-mono">{agent.calls}</span>
                                </p>
                            ))}
                        </div>
                    )}
                </div>
            );
        }
        return null;
    };

    return (
        <Card className="p-6">
            <div className="flex justify-between items-center mb-4">
                <div>
                    <h3 className="font-bold text-lg">Model API Usage</h3>
                    <p className="text-xs text-muted-foreground">API calls per model across all agents</p>
                </div>
                <div className="flex gap-2">
                    <button
                        onClick={() => setChartType('bar')}
                        className={`px-3 py-1 text-xs rounded ${chartType === 'bar' ? 'bg-primary text-primary-foreground' : 'bg-muted'}`}
                    >
                        Bar Chart
                    </button>
                    <button
                        onClick={() => setChartType('pie')}
                        className={`px-3 py-1 text-xs rounded ${chartType === 'pie' ? 'bg-primary text-primary-foreground' : 'bg-muted'}`}
                    >
                        Pie Chart
                    </button>
                </div>
            </div>

            {modelData.length === 0 ? (
                <div className="h-80 flex items-center justify-center text-muted-foreground">
                    No model usage data available yet
                </div>
            ) : chartType === 'bar' ? (
                <ResponsiveContainer width="100%" height={400}>
                    <BarChart data={modelData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                        <XAxis
                            dataKey="model"
                            angle={-45}
                            textAnchor="end"
                            height={120}
                            tick={{ fontSize: 12 }}
                        />
                        <YAxis tick={{ fontSize: 12 }} />
                        <Tooltip content={<CustomTooltip />} />
                        <Legend />
                        <Bar dataKey="calls" fill="#3b82f6" name="API Calls" />
                    </BarChart>
                </ResponsiveContainer>
            ) : (
                <ResponsiveContainer width="100%" height={400}>
                    <PieChart>
                        <Pie
                            data={modelData}
                            dataKey="calls"
                            nameKey="model"
                            cx="50%"
                            cy="50%"
                            outerRadius={120}
                            label={({ model, calls }) => `${model}: ${calls}`}
                            labelLine={false}
                        >
                            {modelData.map((entry, index) => (
                                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                            ))}
                        </Pie>
                        <Tooltip content={<CustomTooltip />} />
                    </PieChart>
                </ResponsiveContainer>
            )}

            {/* Summary Stats */}
            <div className="grid grid-cols-3 gap-4 mt-6 pt-4 border-t">
                <div className="text-center">
                    <p className="text-xs text-muted-foreground">Total Models</p>
                    <p className="text-2xl font-bold">{modelData.length}</p>
                </div>
                <div className="text-center">
                    <p className="text-xs text-muted-foreground">Total API Calls</p>
                    <p className="text-2xl font-bold">
                        {modelData.reduce((sum, m) => sum + m.calls, 0).toLocaleString()}
                    </p>
                </div>
                <div className="text-center">
                    <p className="text-xs text-muted-foreground">Total Tokens</p>
                    <p className="text-2xl font-bold">
                        {modelData.reduce((sum, m) => sum + m.tokens, 0).toLocaleString()}
                    </p>
                </div>
            </div>
        </Card>
    );
};
