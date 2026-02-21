import React, { useEffect, useRef } from 'react';
import useNeuralLinkStore from '../stores/NeuralLinkStore';

const KernelMonitor = () => {
    const { events, isPaused } = useNeuralLinkStore();
    const bottomRef = useRef(null);

    useEffect(() => {
        if (!isPaused && bottomRef.current) {
            bottomRef.current.scrollIntoView({ behavior: 'smooth' });
        }
    }, [events, isPaused]);

    return (
        <div className="w-full h-full bg-black font-mono text-xs p-4 overflow-y-auto custom-scrollbar">
            {events.slice().reverse().map((event, i) => ( // Show oldest first (terminal style)
                <div key={event.id} className="mb-1 border-b border-gray-900 pb-1 hover:bg-gray-900">
                    <span className="text-gray-500">[{new Date(event.timestamp).toLocaleTimeString()}]</span>
                    <span className={`mx-2 font-bold ${event.type === 'error' ? 'text-red-500' :
                            event.type === 'thought' ? 'text-purple-400' :
                                'text-green-400'
                        }`}>
                        {event.type.toUpperCase()}
                    </span>
                    <span className="text-blue-300 mr-2">@{event.source}:</span>
                    <span className="text-gray-300 break-all whitespace-pre-wrap">
                        {typeof event.content === 'object' ? JSON.stringify(event.content) : event.content}
                    </span>
                </div>
            ))}
            <div ref={bottomRef} />
        </div>
    );
};

export default KernelMonitor;
