import React from 'react';
import { useChatStore } from '../stores/appStore';
import { Activity, AlertCircle, CheckCircle } from 'lucide-react';

export function StatusBar() {
    const { kernelStatus } = useChatStore();

    const getStatusIcon = () => {
        switch (kernelStatus.status) {
            case 'online':
                return <CheckCircle className="w-5 h-5 text-green-500" />;
            case 'error':
                return <AlertCircle className="w-5 h-5 text-yellow-500" />;
            default:
                return <Activity className="w-5 h-5 text-red-500" />;
        }
    };

    const getStatusText = () => {
        switch (kernelStatus.status) {
            case 'online':
                return 'Kernel Online';
            case 'error':
                return 'Kernel Error';
            default:
                return 'Kernel Offline';
        }
    };

    const getStatusColor = () => {
        switch (kernelStatus.status) {
            case 'online':
                return 'text-green-500';
            case 'error':
                return 'text-yellow-500';
            default:
                return 'text-red-500';
        }
    };

    return (
        <div className="flex items-center gap-3">
            <div className="flex items-center gap-2">
                {getStatusIcon()}
                <span className={`text-sm font-medium ${getStatusColor()}`}>
                    {getStatusText()}
                </span>
            </div>

            {kernelStatus.status === 'online' && kernelStatus.latency && (
                <div className="text-sm text-sovereign-text-dim text-white/50">
                    {kernelStatus.latency}ms
                </div>
            )}

            {kernelStatus.status === 'offline' && (
                <button
                    onClick={() => window.location.reload()}
                    className="btn-secondary text-sm py-1 px-3 rounded bg-white/10 hover:bg-white/20 text-white"
                >
                    Retry
                </button>
            )}
        </div>
    );
}
