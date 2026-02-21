import React, { useEffect, useRef } from 'react';
import { useChatStore } from '../../lib/sovereign/store';
import { User, Bot, Terminal, Cpu } from 'lucide-react';
import { Badge } from '../UIComponents';
import { ThoughtBlock } from './ThoughtBlock';

export const MessageList = () => {
    const { messages, thoughtStream, phase } = useChatStore();
    const bottomRef = useRef(null);

    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages]);

    return (
        <div className="flex flex-col space-y-6 p-6">
            {messages.map((msg, idx) => (
                <MessageItem key={msg.id || idx} message={msg} />
            ))}

            {/* Thought Stream (Active Thinking) */}
            {(phase === 'EXECUTING' || phase === 'STREAMING' || thoughtStream.length > 0) && (
                <ThoughtBlock
                    thoughts={thoughtStream}
                    isActive={phase === 'EXECUTING' || phase === 'STREAMING'}
                />
            )}

            <div ref={bottomRef} />
        </div>
    );
};

const MessageItem = ({ message }) => {
    const isUser = message.role === 'user';
    const isSystem = message.role === 'system'; // Kernel Output
    const isAssistant = message.role === 'assistant'; // Orchestrator

    if (isUser) {
        return (
            <div className="flex justify-end animate-in fade-in slide-in-from-bottom-2 duration-300">
                <div className="bg-[var(--glass-highlight)] text-white rounded-2xl rounded-tr-none py-3 px-5 max-w-[80%] border border-white/5 relative group shadow-lg backdrop-blur-sm">
                    <p className="text-sm whitespace-pre-wrap">{message.content}</p>
                    <div className="absolute -right-2 -top-2 bg-black rounded-full p-1 border border-white/10 opacity-0 group-hover:opacity-100 transition-opacity">
                        <User className="w-3 h-3 text-white/60" />
                    </div>
                </div>
            </div>
        );
    }

    if (isAssistant) {
        return (
            <div className="flex justify-start animate-in fade-in slide-in-from-bottom-2 duration-300 bg-white/5 border border-white/5 rounded-xl rounded-tl-none p-4 max-w-[90%] relative shadow-md">
                <div className="absolute -top-3 left-0 flex items-center gap-2">
                    <Badge variant="primary">ORCHESTRATOR</Badge>
                </div>
                <div className="mt-2 text-sm text-text-dim whitespace-pre-wrap leading-relaxed">
                    {message.content}
                </div>
                {message.metadata && (
                    <div className="mt-3 pt-3 border-t border-white/5 flex gap-3 text-[10px] font-mono opacity-50">
                        <div className="flex items-center gap-1">
                            <Cpu className="w-3 h-3" />
                            {message.metadata.agent}
                        </div>
                        {message.metadata.model && (
                            <div className="flex items-center gap-1 text-[var(--color-primary)]">
                                <span className="opacity-50">|</span>
                                <span>{message.metadata.model}</span>
                            </div>
                        )}
                    </div>
                )}
            </div>
        );
    }

    if (isSystem) {
        return (
            <div className="flex justify-start animate-in fade-in slide-in-from-bottom-2 duration-300 w-full">
                <div className="w-full bg-[#0a0505] border border-[var(--color-primary)]/20 rounded-lg p-4 font-mono text-xs text-[var(--color-primary)]/90 overflow-x-auto shadow-[inset_0_0_20px_rgba(0,255,100,0.05)]">
                    <div className="flex items-center gap-2 mb-2 border-b border-[var(--color-primary)]/10 pb-2">
                        <Terminal className="w-3 h-3" />
                        <span className="uppercase font-bold tracking-widest opacity-60">Kernel Output</span>
                    </div>
                    <pre className="whitespace-pre-wrap">{message.content}</pre>
                </div>
            </div>
        );
    }

    return null;
};
