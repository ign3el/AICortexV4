import React, { useEffect, useRef, useState } from 'react';
import mermaid from 'mermaid';
import { Card, Badge } from './UIComponents';
import { Clock, CheckCircle, XCircle, Loader } from 'lucide-react';

// Initialize Mermaid
mermaid.initialize({
    startOnLoad: true,
    theme: 'dark',
    themeVariables: {
        primaryColor: '#3b82f6',
        primaryTextColor: '#fff',
        primaryBorderColor: '#1e40af',
        lineColor: '#6b7280',
        secondaryColor: '#10b981',
        tertiaryColor: '#ef4444'
    }
});

export const ExecutionTimeline = ({ executionData, pipelineId, serverMermaid }) => {
    const mermaidRef = useRef(null);
    const [diagram, setDiagram] = useState('');
    const [selectedStepIndex, setSelectedStepIndex] = useState(null);

    // Expose click handler to window for Mermaid
    useEffect(() => {
        window.mermaidClick = (nodeId) => {
            // NodeID format: AgentName_Index
            const parts = nodeId.split('_');
            const index = parseInt(parts[parts.length - 1]);
            if (!isNaN(index)) {
                setSelectedStepIndex(index);
            }
        };
        return () => {
            delete window.mermaidClick;
        }
    }, []);

    useEffect(() => {
        // V4.2: Prioritize server-rendered Mermaid if available
        if (serverMermaid) {
            setDiagram(serverMermaid);
        } else if (executionData && executionData.length > 0) {
            const mermaidDiagram = generateMermaidDiagram(executionData);
            setDiagram(mermaidDiagram);
        }
    }, [executionData, serverMermaid]);

    useEffect(() => {
        const renderDiagram = async () => {
            if (diagram && mermaidRef.current) {
                try {
                    mermaidRef.current.innerHTML = '';
                    const id = `mermaid-container-${Math.random().toString(36).substr(2, 9)}`;
                    // Configure security level to allow click events
                    mermaid.initialize({
                        startOnLoad: false,
                        securityLevel: 'loose',
                        theme: 'dark'
                    });
                    const { svg } = await mermaid.render(id, diagram);
                    mermaidRef.current.innerHTML = svg;
                } catch (error) {
                    console.error('Mermaid render failed:', error);
                    mermaidRef.current.innerHTML = `<pre class="text-xs text-red-400 font-mono">${diagram}</pre>`;
                }
            }
        };

        renderDiagram();
    }, [diagram]);

    const parseCustomDate = (dateStr) => {
        if (!dateStr) return 0;
        if (!dateStr.includes('/')) return new Date(dateStr).getTime();
        try {
            const [datePart, timePart] = dateStr.split(', ');
            const [day, month, year] = datePart.split('/');
            let [time, modifier] = timePart.split(' ');
            let [hours, minutes, seconds] = time.split(':');
            if (hours === '12') hours = '00';
            if (modifier === 'PM') hours = parseInt(hours, 10) + 12;
            return new Date(`${year}-${month}-${day}T${hours}:${minutes}:${seconds}`).getTime();
        } catch {
            return 0;
        }
    };

    const generateMermaidDiagram = (data) => {
        const sortedData = [...data].sort((a, b) =>
            parseCustomDate(a.timestamp) - parseCustomDate(b.timestamp)
        );

        let mermaidCode = 'graph TD\n';
        const nodes = [];
        const edges = [];
        const clicks = [];

        sortedData.forEach((step, index) => {
            const nodeId = `${step.agent || 'unknown'}_${index}`.replace(/[^a-zA-Z0-9_]/g, '_');
            const duration = step.duration_ms ? `${(step.duration_ms / 1000).toFixed(1)}s` : 'N/A';

            // Node Definition
            nodes.push(`    ${nodeId}["${step.agent} <br/> ${duration}"]`);

            // Styling
            const status_lower = step.status?.toLowerCase();
            if (['success', 'approved'].includes(status_lower)) {
                nodes.push(`    style ${nodeId} fill:#10b981,stroke:#059669,stroke-width:2px,color:#fff`);
            } else if (status_lower === 'failure') {
                nodes.push(`    style ${nodeId} fill:#ef4444,stroke:#dc2626,stroke-width:2px,color:#fff`);
            } else if (status_lower === 'running') {
                nodes.push(`    style ${nodeId} fill:#f59e0b,stroke:#d97706,stroke-width:2px,color:#fff`);
            }

            // Interactive Click
            clicks.push(`    click ${nodeId} mermaidClick`);

            // Edge
            if (index < sortedData.length - 1) {
                const nextNodeId = `${sortedData[index + 1].agent || 'unknown'}_${index + 1}`.replace(/[^a-zA-Z0-9_]/g, '_');
                edges.push(`    ${nodeId} --> ${nextNodeId}`);
            }
        });

        mermaidCode += nodes.join('\n') + '\n';
        mermaidCode += edges.join('\n') + '\n';
        mermaidCode += clicks.join('\n') + '\n';

        return mermaidCode;
    };

    // Helper to get selected step data
    const getSelectedStep = () => {
        if (selectedStepIndex !== null && executionData && executionData[selectedStepIndex]) {
            return executionData[selectedStepIndex];
        }
        return null;
    };

    // Sort execution data for consistent indexing
    const sortedExecutionData = executionData ? [...executionData].sort((a, b) =>
        parseCustomDate(a.timestamp) - parseCustomDate(b.timestamp)
    ) : [];

    const selectedStep = selectedStepIndex !== null ? sortedExecutionData[selectedStepIndex] : null;

    return (
        <Card className="p-6">
            <div className="flex justify-between items-start mb-4">
                <div>
                    <h3 className="font-bold text-lg flex items-center gap-2">
                        <Clock className="w-5 h-5" />
                        Execution Flow (Interactive)
                    </h3>
                    <p className="text-xs text-muted-foreground">
                        Click a node to view details.
                    </p>
                </div>
            </div>

            {/* Mermaid Diagram */}
            <div className="bg-muted/30 p-4 rounded-lg overflow-x-auto min-h-[150px] flex items-center justify-center cursor-pointer">
                {diagram ? (
                    <div ref={mermaidRef} className="mermaid" />
                ) : (
                    <div className="text-center text-muted-foreground">No execution data</div>
                )}
            </div>

            {/* Selected Step Details */}
            {selectedStep && (
                <div className="mt-6 border-t pt-4 animate-in fade-in slide-in-from-top-4 duration-300">
                    <div className="flex justify-between items-center mb-2">
                        <h4 className="font-bold text-md flex items-center gap-2">
                            <Bot className="w-4 h-4 text-primary" />
                            Step {selectedStepIndex + 1}: {selectedStep.agent}
                        </h4>
                        <Badge variant={['success', 'approved'].includes(selectedStep.status?.toLowerCase()) ? "success" : "destructive"}>
                            {selectedStep.status}
                        </Badge>
                    </div>

                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs mb-4">
                        <div className="bg-muted p-2 rounded">
                            <span className="text-muted-foreground block">Model</span>
                            <span className="font-mono">{selectedStep.model_used || "N/A"}</span>
                        </div>
                        <div className="bg-muted p-2 rounded">
                            <span className="text-muted-foreground block">Duration</span>
                            <span className="font-mono">{selectedStep.duration_ms}ms</span>
                        </div>
                        <div className="bg-muted p-2 rounded">
                            <span className="text-muted-foreground block">Tokens</span>
                            <span className="font-mono">{selectedStep.tokens_used || 0}</span>
                        </div>
                        <div className="bg-muted p-2 rounded">
                            <span className="text-muted-foreground block">Time</span>
                            <span className="font-mono">{selectedStep.timestamp}</span>
                        </div>
                    </div>

                    {/* Quick Data Preview (JSON) */}
                    <div className="bg-black/80 text-green-400 p-3 rounded font-mono text-xs overflow-x-auto max-h-40">
                        <pre>{JSON.stringify(selectedStep.data || {}, null, 2)}</pre>
                    </div>
                </div>
            )}

            {!selectedStep && sortedExecutionData.length > 0 && (
                <div className="mt-4 text-center text-xs text-muted-foreground italic">
                    Select a node in the graph to view specific output.
                </div>
            )}
        </Card>
    );
};

export const MermaidGraph = ExecutionTimeline;
