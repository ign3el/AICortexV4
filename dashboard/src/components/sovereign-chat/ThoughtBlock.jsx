import React, { useState, useEffect, useRef } from 'react';
import { ChevronDown, ChevronRight, Brain, Activity, CheckCircle, Clock } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

export const ThoughtBlock = ({ thoughts = [], isActive = false }) => {
    const [isExpanded, setIsExpanded] = useState(isActive);
    const [expandedSteps, setExpandedSteps] = useState({});
    const bottomRef = useRef(null);

    // Auto-expand when active, auto-scroll when new thoughts arrive
    useEffect(() => {
        if (isActive) {
            setIsExpanded(true);
            bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
        }
    }, [thoughts, isActive]);

    // Auto-expand first step on initial render
    useEffect(() => {
        if (thoughts.length > 0 && Object.keys(expandedSteps).length === 0) {
            setExpandedSteps({ 0: true });
        }
    }, [thoughts]);

    const toggleStepExpand = (stepIndex) => {
        setExpandedSteps(prev => ({
            ...prev,
            [stepIndex]: !prev[stepIndex]
        }));
    };

    const getStepPreview = (content, maxChars = 150) => {
        if (content.length <= maxChars) return content;
        return content.substring(0, maxChars).trim() + '...';
    };

    if (!thoughts || thoughts.length === 0) return null;

    return (
        <div className="animate-in fade-in slide-in-from-bottom-2 duration-300 w-full mb-4">
            <div className="bg-white/5 border border-white/10 rounded-2xl overflow-hidden backdrop-blur-2xl shadow-xl transition-all duration-500 hover:border-sovereign-cyan/30">
                {/* Header / Toggle */}
                <div
                    onClick={() => setIsExpanded(!isExpanded)}
                    className="flex justify-between items-center p-3 cursor-pointer hover:bg-white/5 transition-colors select-none"
                >
                    <div className="flex items-center gap-2">
                        <div className={`p-1.5 rounded-lg ${isActive ? 'bg-sovereign-cyan/20 animate-pulse' : 'bg-white/5'}`}>
                            <Brain className={`w-3.5 h-3.5 ${isActive ? 'text-sovereign-cyan' : 'text-white/40'}`} />
                        </div>
                        <span className="text-[10px] font-bold uppercase tracking-[0.2em] text-white/60">
                            {isActive ? "Thinking..." : "Reasoning Trace"}
                        </span>
                        {isActive && (
                            <Activity className="w-3 h-3 text-sovereign-cyan animate-pulse ml-2" />
                        )}
                    </div>
                    <div className="flex items-center gap-2">
                        <span className="text-[9px] bg-white/5 px-2 py-0.5 rounded-full text-white/30 font-mono tracking-tighter">
                            {thoughts.length} steps
                        </span>
                        {isExpanded ? <ChevronDown className="w-3.5 h-3.5 text-white/20" /> : <ChevronRight className="w-3.5 h-3.5 text-white/20" />}
                    </div>
                </div>

                {/* Content Stream */}
                <AnimatePresence>
                    {isExpanded && (
                        <motion.div
                            initial={{ opacity: 0, height: 0 }}
                            animate={{ opacity: 1, height: 'auto' }}
                            exit={{ opacity: 0, height: 0 }}
                            transition={{ duration: 0.3 }}
                            className="p-4 bg-black/20 font-sans text-xs space-y-3 max-h-96 overflow-y-auto custom-scrollbar border-t border-white/5"
                        >
                            {thoughts.map((thought, idx) => (
                                <motion.div
                                    key={idx}
                                    initial={{ opacity: 0, x: -8 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    transition={{ duration: 0.2, delay: idx * 0.05 }}
                                    className="space-y-2"
                                >
                                    {/* Step Header */}
                                    <div
                                        onClick={() => toggleStepExpand(idx)}
                                        className="flex items-center gap-2 cursor-pointer hover:opacity-80 transition-opacity"
                                    >
                                        {/* Step Indicator */}
                                        <div className="flex items-center gap-2 flex-shrink-0">
                                            <div className="w-5 h-5 rounded-full bg-white/10 border border-white/20 flex items-center justify-center text-[9px] font-bold text-white/60">
                                                {thought.step}
                                            </div>
                                            {isActive && idx === thoughts.length - 1 ? (
                                                <div className="w-2 h-2 rounded-full bg-sovereign-cyan animate-pulse" />
                                            ) : (
                                                <CheckCircle className="w-3 h-3 text-white/20" />
                                            )}
                                        </div>

                                        {/* Preview Text */}
                                        <span className="text-white/70 text-xs leading-relaxed flex-1 truncate">
                                            {getStepPreview(thought.content, 100)}
                                        </span>

                                        {/* Expand Toggle */}
                                        <div className="flex-shrink-0">
                                            {expandedSteps[idx] ? (
                                                <ChevronDown className="w-3 h-3 text-white/30" />
                                            ) : (
                                                <ChevronRight className="w-3 h-3 text-white/30" />
                                            )}
                                        </div>
                                    </div>

                                    {/* Expanded Content */}
                                    <AnimatePresence>
                                        {expandedSteps[idx] && (
                                            <motion.div
                                                initial={{ opacity: 0, height: 0 }}
                                                animate={{ opacity: 1, height: 'auto' }}
                                                exit={{ opacity: 0, height: 0 }}
                                                transition={{ duration: 0.2 }}
                                                className="ml-7 pl-3 border-l border-white/10 bg-black/30 rounded px-3 py-2"
                                            >
                                                <div className="text-white/70 leading-relaxed whitespace-pre-wrap break-words text-[11px] selection:bg-sovereign-cyan/30">
                                                    {thought.content}
                                                </div>
                                            </motion.div>
                                        )}
                                    </AnimatePresence>
                                </motion.div>
                            ))}
                            <div ref={bottomRef} />
                        </motion.div>
                    )}
                </AnimatePresence>
            </div>
        </div>
    );
};
