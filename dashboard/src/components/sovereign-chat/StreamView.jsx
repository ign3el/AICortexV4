import React, { useEffect, useState, useRef } from 'react';
import { useChatStore } from '../stores/appStore';
import { kernelService } from '../services/kernelService';
// DISABLED: Thought parsing - focus on core UI first
// import { parseThoughts } from '../../utils/thoughtParser';
import { Loader2, CheckCircle, AlertCircle, Sparkles } from 'lucide-react';

export function StreamView({ executionId, prompt, target = 'chat-only' }) {
    const [events, setEvents] = useState([]);
    const [status, setStatus] = useState('running'); // 'running' | 'complete' | 'error'
    const [streamedThoughts, setStreamedThoughts] = useState('');
    const [streamedAnswer, setStreamedAnswer] = useState('');
    const scrollRef = useRef(null);
    const accumulatedThoughtsRef = useRef('');
    const accumulatedAnswerRef = useRef('');

    const lastStageRef = useRef('brainstorm');
    const {
        setIsExecuting,
        addMessage,
        setIsAwaitingConfirmation,
        selectedOrchestratorModel,
        sessionId
    } = useChatStore();

    // Auto-scroll logic
    useEffect(() => {
        if (scrollRef.current) {
            scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
        }
    }, [events, streamedThoughts, streamedAnswer]);

    useEffect(() => {
        if (!executionId && !prompt) {
            setStatus('idle');
            return;
        }

        let eventSource;
        if (executionId) {
            eventSource = kernelService.createStreamConnection(executionId);
        } else if (prompt) {
            // V5.6: Pass model and session for intent locking and enforcement
            eventSource = kernelService.getAIStream(prompt, selectedOrchestratorModel, sessionId, target);
        } else {
            return;
        }

        const onToken = (data) => {
            try {
                const payload = typeof data === 'string' ? JSON.parse(data) : data;
                setEvents(prev => [...prev, payload]);

                if (payload.stage) {
                    lastStageRef.current = payload.stage;
                }

                if (payload.type === 'answer' || payload.type === 'execution' || payload.type === 'error') {
                    setStreamedAnswer(prev => prev + (payload.token || ''));
                    accumulatedAnswerRef.current += (payload.token || '');
                } else if (payload.type === 'thought') {
                    setStreamedThoughts(prev => prev + (payload.token || ''));
                    accumulatedThoughtsRef.current += (payload.token || '');
                }

                if (payload.stage === 'proposal') {
                    // Logic to show confirmation button could happen here via store
                }
            } catch (e) {
                console.error("Failed to parse token:", data, e);
            }
        };

        const onDone = () => {
            // DISABLED: Thought parsing disabled to isolate UI issues
            // const timestamp = new Date();
            // const parsedThoughts = parseThoughts(accumulatedThoughtsRef.current, timestamp);

            // V5.7 Fix: Call addMessage BEFORE unmounting StreamView
            addMessage({
                id: Date.now().toString(),
                role: 'assistant',
                content: accumulatedAnswerRef.current || "Task completed.",
                timestamp: new Date(),
                thoughts: [],  // Empty array - thoughts disabled for now
                isStreaming: false,
                isProposal: lastStageRef.current === 'proposal'
            });

            setStatus('complete');

            // Small delay to allow store update before unmount
            setTimeout(() => {
                setIsExecuting(false);
                if (lastStageRef.current === 'proposal') {
                    setIsAwaitingConfirmation(true);
                }
            }, 50);

            if (eventSource) eventSource.close();
        };

        eventSource.onmessage = (event) => onToken(event.data);
        eventSource.addEventListener('done', onDone);
        eventSource.onerror = () => {
            setStatus('error');
            setIsExecuting(false);
            if (eventSource) eventSource.close();
        };

        return () => {
            if (eventSource) {
                eventSource.removeEventListener('done', onDone);
                eventSource.close();
            }
        };
    }, [executionId, prompt, target, setIsExecuting, addMessage, setIsAwaitingConfirmation]);

    return (
        <div className="mt-4 glass-panel p-4 rounded-lg bg-black/40 border border-white/10 shadow-2xl">
            <div className="flex items-center justify-between mb-4 border-b border-white/5 pb-2">
                <div className="flex items-center gap-2">
                    {status === 'running' && <Loader2 className="w-4 h-4 text-sovereign-cyan animate-spin text-[#00f3ff]" />}
                    {status === 'complete' && <CheckCircle className="w-4 h-4 text-green-500" />}
                    {status === 'error' && <AlertCircle className="w-4 h-4 text-red-500" />}

                    <h3 className="text-sm font-bold text-white uppercase tracking-widest flex items-center gap-2">
                        {status === 'running' && 'Sovereign Stream'}
                        {status === 'complete' && 'Execution Finished'}
                        {status === 'error' && 'Stream Interrupted'}
                        <span className="text-[10px] bg-white/10 px-1.5 py-0.5 rounded text-white/60">V5.2</span>
                    </h3>
                </div>

                {target === 'chat-only' && (
                    <div className="flex items-center gap-2 text-[10px] text-sovereign-cyan/60 animate-pulse">
                        <Sparkles className="w-3 h-3" />
                        BRAINSTORMING
                    </div>
                )}
            </div>

            <div
                ref={scrollRef}
                className="space-y-4 max-h-[600px] overflow-y-auto pr-2 custom-scrollbar"
            >
                {/* Unified Rich Stream (V5.5) */}
                <div className="space-y-2">
                    {events.map((token, i) => {
                        const isThought = token.type === 'thought';
                        const visual = token.visual || {};
                        const colorClass =
                            visual.color === 'blue' ? 'text-blue-400' :
                                visual.color === 'green' ? 'text-green-400' :
                                    visual.color === 'orange' ? 'text-orange-400' :
                                        visual.color === 'pastel' ? 'text-purple-300' : 'text-white/70';

                        return (
                            <div
                                key={i}
                                className={`animate-in fade-in duration-300 flex flex-col`}
                                style={{ paddingLeft: `${(visual.indent || 0) * 12}px` }}
                            >
                                {visual.prefix && (
                                    <div className="text-[10px] opacity-40 uppercase tracking-tighter mb-0.5">
                                        {visual.emoji && <span className="mr-1">{visual.emoji}</span>}
                                        {visual.prefix}
                                    </div>
                                )}
                                <div className={`text-sm leading-relaxed ${colorClass} ${visual.style === 'bold' ? 'font-bold' : ''} ${visual.style === 'italic' ? 'italic opacity-80' : ''} whitespace-pre-wrap`}>
                                    {!visual.prefix && visual.emoji && <span className="mr-2">{visual.emoji}</span>}
                                    {token.token}
                                </div>
                            </div>
                        );
                    })}
                    {status === 'running' && (
                        <div className="inline-block w-2 h-4 bg-sovereign-cyan animate-pulse ml-1 align-middle"></div>
                    )}
                </div>
            </div>
        </div>
    );
}
