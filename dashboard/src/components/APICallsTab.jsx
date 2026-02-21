import React, { useState, useEffect } from 'react';
import { Activity, Search } from 'lucide-react';
import { Card, Badge, Modal, DataVisualizer } from './UIComponents';

const API_BASE = `${window.location.origin}/api`;

export const APICallsTab = ({ lastRefreshed }) => {
    const [apiCalls, setApiCalls] = useState([]);
    const [selectedCall, setSelectedCall] = useState(null);
    const [searchTerm, setSearchTerm] = useState('');

    useEffect(() => {
        fetch(`${API_BASE}/dashboard/api_calls?limit=100`)
            .then(res => res.json())
            .then(data => setApiCalls(data.log || []))
            .catch(console.error);
    }, [lastRefreshed]);

    const formatDateTime = (timestamp) => {
        if (!timestamp) return 'N/A';
        const date = new Date(timestamp);
        return date.toLocaleString('en-AE', {
            timeZone: 'Asia/Dubai',
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
            hour12: true
        });
    };

    const filteredCalls = apiCalls.filter(call =>
        !searchTerm ||
        call.agent?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        call.model?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        call.status?.toLowerCase().includes(searchTerm.toLowerCase())
    );

    return (
        <div className="space-y-4">
            {/* Search Bar */}
            <div className="flex items-center gap-2 bg-card p-4 rounded-lg border">
                <Search className="w-5 h-5 text-muted-foreground" />
                <input
                    type="text"
                    placeholder="Search by agent, model, or status..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="flex-1 bg-transparent outline-none"
                />
            </div>

            {/* API Calls List */}
            {filteredCalls.length === 0 ? (
                <div className="p-12 text-center text-muted-foreground border-2 border-dashed rounded">
                    {apiCalls.length === 0 ? 'No API calls recorded yet.' : 'No matching calls found.'}
                </div>
            ) : (
                <div className="grid gap-3">
                    {filteredCalls.slice().reverse().map((call, idx) => (
                        <Card
                            key={idx}
                            className="p-4 cursor-pointer hover:shadow-md hover:bg-muted/20 transition-all"
                            onClick={() => setSelectedCall(call)}
                        >
                            <div className="flex justify-between items-start">
                                <div className="flex-1">
                                    <div className="flex items-center gap-2 mb-1">
                                        <span className="font-bold">{call.agent}</span>
                                        <Badge variant="outline">{call.model}</Badge>
                                    </div>
                                    <div className="text-xs text-muted-foreground font-mono">{formatDateTime(call.timestamp)}</div>
                                    <div className="text-xs text-muted-foreground mt-1">
                                        Tokens: {call.tokens?.toLocaleString() || 0} | Cost: ${(call.cost !== undefined ? call.cost : (call.tokens || 0) / 1000000 * 0.10).toFixed(6)} | Mode: {call.mode || 'N/A'}
                                    </div>
                                </div>
                                <Badge variant={call.status?.toLowerCase() === "success" ? "success" : "destructive"}>
                                    {call.status}
                                </Badge>
                            </div>
                        </Card>
                    ))}
                </div>
            )}

            {/* Detail Modal */}
            <Modal
                isOpen={!!selectedCall}
                onClose={() => setSelectedCall(null)}
                title="API Call Details"
                className="max-w-4xl"
            >
                {selectedCall && (
                    <div className="space-y-4">
                        <div className="grid grid-cols-2 gap-4 bg-muted p-4 rounded-lg">
                            <div>
                                <span className="text-xs text-muted-foreground">Agent</span>
                                <div className="font-bold">{selectedCall.agent}</div>
                            </div>
                            <div>
                                <span className="text-xs text-muted-foreground">Model</span>
                                <div className="font-mono text-sm">{selectedCall.model}</div>
                            </div>
                            <div>
                                <span className="text-xs text-muted-foreground">Timestamp (UAE)</span>
                                <div className="font-mono text-sm">{formatDateTime(selectedCall.timestamp)}</div>
                            </div>
                            <div>
                                <span className="text-xs text-muted-foreground">Status</span>
                                <div><Badge variant={selectedCall.status?.toLowerCase() === "success" ? "success" : "destructive"}>{selectedCall.status}</Badge></div>
                            </div>
                            <div>
                                <span className="text-xs text-muted-foreground">Tokens / Cost</span>
                                <div className="font-mono text-lg font-bold">
                                    {selectedCall.tokens?.toLocaleString() || 0}
                                    <span className="text-sm font-normal text-muted-foreground ml-2">(${(selectedCall.cost !== undefined ? selectedCall.cost : (selectedCall.tokens || 0) / 1000000 * 0.10).toFixed(6)})</span>
                                </div>
                            </div>
                            <div>
                                <span className="text-xs text-muted-foreground">Approval Type</span>
                                <div>{selectedCall.approval_type || 'Auto'}</div>
                            </div>
                        </div>

                        <div className="border-t pt-4">
                            <h4 className="font-bold text-sm mb-2">Request Payload</h4>
                            <div className="bg-muted p-4 rounded text-sm space-y-3">
                                <div className="flex justify-between items-center border-b pb-2">
                                    <span className="font-semibold text-xs text-muted-foreground uppercase">Agent</span>
                                    <span className="font-bold text-primary">{selectedCall.request_payload?.agent_name}</span>
                                </div>
                                <div className="space-y-1">
                                    <span className="font-semibold text-xs text-muted-foreground uppercase">Task</span>
                                    <div className="p-2 bg-background/50 rounded border text-xs italic">"{selectedCall.request_payload?.task}"</div>
                                </div>

                                {selectedCall.request_payload?.context && (
                                    <div className="space-y-1">
                                        <DataVisualizer
                                            data={selectedCall.request_payload.context}
                                            label="Context Details"
                                        />
                                    </div>
                                )}
                            </div>
                        </div>
                        <div className="border-t pt-4">
                            <h4 className="font-bold text-sm mb-2">Response / Error</h4>
                            <div className="bg-muted p-4 rounded text-sm space-y-3">
                                {selectedCall.response_payload?.message && (
                                    <div className="flex gap-2 items-start">
                                        <span className="font-semibold text-xs text-muted-foreground uppercase mt-0.5">Message:</span>
                                        <span className="font-medium">{selectedCall.response_payload.message}</span>
                                    </div>
                                )}
                                {selectedCall.response_payload?.data && (
                                    <div className="space-y-1">
                                        <DataVisualizer
                                            data={selectedCall.response_payload.data}
                                            label="Response Data"
                                        />
                                    </div>
                                )}
                                {selectedCall.error && (
                                    <div className="p-3 bg-red-500/10 border border-red-500/20 text-red-600 rounded">
                                        <span className="font-bold text-xs uppercase block mb-1">Error Trace</span>
                                        <div className="font-mono text-xs">{selectedCall.error}</div>
                                    </div>
                                )}
                            </div>
                        </div>
                    </div>
                )}
            </Modal>
        </div>
    );
};
