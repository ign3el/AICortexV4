import React, { useEffect, useState } from 'react';
import { Clock, MessageSquare, Trash2 } from 'lucide-react';
import { useChatStore, chatStore } from '../../lib/sovereign/store';
import { storage } from '../../lib/sovereign/storage';

export const HistoryPanel = () => {
    const { toggleHistory } = useChatStore();
    const [sessions, setSessions] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchSessions = async () => {
            try {
                const allSessions = await storage.getSessions();
                // Sort by date (newest first)
                const sorted = allSessions.sort((a, b) => new Date(b.updatedAt) - new Date(a.updatedAt));
                setSessions(sorted);
            } catch (e) {
                console.error("Failed to load sessions", e);
            } finally {
                setLoading(false);
            }
        };
        fetchSessions();
    }, []);

    const handleLoadSession = async (sessionId) => {
        try {
            const messages = await storage.getHistory(sessionId);
            chatStore.loadSession(messages, sessionId);
        } catch (e) {
            console.error("Failed to load session messages", e);
        }
    };

    return (
        <div className="absolute inset-0 bg-black/95 backdrop-blur-xl z-40 animate-in fade-in flex flex-col">
            <div className="p-4 border-b border-white/10 flex justify-between items-center shrink-0">
                <div className="flex items-center gap-2">
                    <Clock className="w-4 h-4 text-[var(--color-primary)]" />
                    <span className="text-xs font-bold uppercase tracking-widest">Chat History</span>
                </div>
                <button onClick={toggleHistory} className="text-white/50 hover:text-white transition-colors">&times;</button>
            </div>

            <div className="flex-1 overflow-y-auto p-2 space-y-2">
                {loading ? (
                    <div className="p-4 text-center text-white/30 text-xs">Loading Archives...</div>
                ) : sessions.length === 0 ? (
                    <div className="h-full flex flex-col items-center justify-center text-white/30 gap-2">
                        <MessageSquare className="w-8 h-8 opacity-50" />
                        <span className="text-[10px] uppercase tracking-widest">No Saved Chats</span>
                    </div>
                ) : (
                    sessions.map((session) => (
                        <div
                            key={session.id}
                            onClick={() => handleLoadSession(session.id)}
                            className="glass-panel p-3 flex flex-col gap-2 hover:bg-white/5 transition-colors border-l-2 border-transparent hover:border-[var(--color-primary)] cursor-pointer group"
                        >
                            <div className="flex justify-between items-start">
                                <span className="text-xs font-bold text-white/90 line-clamp-1">
                                    {session.title || "Untitled Session"}
                                </span>
                                <span className="text-[9px] text-white/40 font-mono shrink-0">
                                    {new Date(session.updatedAt).toLocaleDateString()}
                                </span>
                            </div>

                            <div className="flex justify-between items-center text-[9px] text-white/40 font-mono">
                                <span className="line-clamp-1 opacity-70">{session.preview || "No messages"}</span>
                            </div>
                        </div>
                    ))
                )}
            </div>

            <div className="p-2 border-t border-white/10 text-center">
                <span className="text-[9px] uppercase tracking-widest text-text-dim opacity-50">Local Encrypted Storage</span>
            </div>
        </div>
    );
};
