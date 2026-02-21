import React, { useState, useEffect } from 'react';
import useNeuralLinkStore from '../stores/NeuralLinkStore';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { atomDark } from 'react-syntax-highlighter/dist/esm/styles/prism';

const EventCard = ({ event, isSelected, onClick }) => {
    const getBorderColor = (type) => {
        switch (type) {
            case 'thought': return 'border-l-purple-500';
            case 'answer': return 'border-l-green-500';
            case 'error': return 'border-l-red-500';
            case 'log': return 'border-l-blue-500';
            default: return 'border-l-gray-600';
        }
    };

    return (
        <div
            onClick={onClick}
            className={`
        p-3 mb-2 rounded bg-opacity-10 cursor-pointer transition-all duration-200
        border-l-4 ${getBorderColor(event.type)}
        ${isSelected ? 'bg-white bg-opacity-10 scale-[1.02]' : 'hover:bg-white hover:bg-opacity-5'}
      `}
        >
            <div className="flex justify-between items-center mb-1">
                <span className="text-xs text-gray-400 font-mono">{new Date(event.timestamp).toLocaleTimeString()}</span>
                <span className={`text-xs font-bold px-2 py-0.5 rounded ${event.type === 'error' ? 'bg-red-900 text-red-200' : 'bg-gray-800 text-gray-300'}`}>
                    {event.type.toUpperCase()}
                </span>
            </div>
            <div className="text-sm font-mono truncate text-gray-300">
                {event.source}
            </div>
            <div className="text-xs text-gray-500 mt-1 line-clamp-2">
                {typeof event.content === 'string' ? event.content.substring(0, 100) : 'Complex Payload'}
            </div>
        </div>
    );
};

const NeuralLinkTab = () => {
    const { events, isConnected, togglePause, isPaused, clearStream } = useNeuralLinkStore();
    const [selectedEvent, setSelectedEvent] = useState(null);

    // Auto-select latest if nothing selected (unless paused)
    useEffect(() => {
        if (!isPaused && events.length > 0 && !selectedEvent) {
            // Optional: Auto-select latest? Maybe too jumpy.
            // setSelectedEvent(events[0]); 
        }
    }, [events, isPaused, selectedEvent]);

    return (
        <div className="flex h-full w-full gap-4 p-4 text-white font-sans">
            {/* LEFT PANEL: STREAM */}
            <div className="w-1/3 flex flex-col glass-panel rounded-xl overflow-hidden">
                {/* Header */}
                <div className="p-4 border-b border-white border-opacity-10 flex justify-between items-center bg-black bg-opacity-40">
                    <div className="flex items-center gap-2">
                        <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`} />
                        <h2 className="font-bold tracking-wider text-sm">NEURAL STREAM</h2>
                    </div>
                    <div className="flex gap-2">
                        <button onClick={togglePause} className="text-xs px-2 py-1 bg-gray-800 hover:bg-gray-700 rounded border border-gray-600 active:scale-95 transition-transform">
                            {isPaused ? 'RESUME ▶' : 'PAUSE ⏸'}
                        </button>
                        <button onClick={clearStream} className="text-xs px-2 py-1 bg-gray-800 hover:bg-red-900 rounded border border-gray-600 active:scale-95 transition-transform">
                            CLEAR 🗑
                        </button>
                    </div>
                </div>

                {/* List */}
                <div className="flex-1 overflow-y-auto p-2 scrollbar-hide">
                    {events.length === 0 && (
                        <div className="text-center text-gray-600 mt-10 italic">No signals detected...</div>
                    )}
                    {events.map((event) => (
                        <EventCard
                            key={event.id}
                            event={event}
                            isSelected={selectedEvent?.id === event.id}
                            onClick={() => setSelectedEvent(event)}
                        />
                    ))}
                </div>
            </div>

            {/* RIGHT PANEL: INSPECTOR */}
            <div className="flex-1 flex flex-col glass-panel-heavy rounded-xl overflow-hidden relative">
                {selectedEvent ? (
                    <>
                        <div className="p-4 border-b border-white border-opacity-10 bg-black bg-opacity-60 flex justify-between items-center">
                            <div>
                                <h3 className="font-bold text-lg text-blue-400">Payload Inspector</h3>
                                <div className="text-xs text-gray-500 font-mono">{selectedEvent.id}</div>
                            </div>
                            <span className="text-xs font-mono text-gray-400">
                                Source: {selectedEvent.source}
                            </span>
                        </div>

                        <div className="flex-1 overflow-y-auto p-0 bg-[#1e1e1e]">
                            <SyntaxHighlighter
                                language="json"
                                style={atomDark}
                                customStyle={{ margin: 0, padding: '1.5rem', fontSize: '0.85rem', background: 'transparent' }}
                                wrapLongLines={true}
                            >
                                {JSON.stringify({
                                    type: selectedEvent.type,
                                    timestamp: selectedEvent.timestamp,
                                    content: tryParse(selectedEvent.content),
                                    metadata: selectedEvent.metadata
                                }, null, 2)}
                            </SyntaxHighlighter>
                        </div>
                    </>
                ) : (
                    <div className="flex-1 flex flex-col items-center justify-center text-gray-600 opacity-50">
                        <div className="text-6xl mb-4">📡</div>
                        <div className="text-xl font-light">Select a signal to decode</div>
                    </div>
                )}
            </div>
        </div>
    );
};

// Helper
const tryParse = (str) => {
    try {
        return typeof str === 'string' ? JSON.parse(str) : str;
    } catch (e) {
        return str;
    }
}

export default NeuralLinkTab;
