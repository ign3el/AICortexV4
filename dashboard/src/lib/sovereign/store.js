import { useSyncExternalStore } from 'react';
import { storage } from './storage';

// LAW 2: EXPLICIT PHASE MACHINE
/**
 * @typedef {"IDLE" | "BRAINSTORM" | "REFINEMENT" | "READY" | "EXECUTING" | "STREAMING" | "COMPLETED" | "ERROR"} ChatPhase
 */

/**
 * @typedef {Object} ChatState
 * @property {ChatPhase} phase
 * @property {Array<Object>} messages
 * @property {Object|null} executionPlan
 * @property {string} activeAgent
 * @property {string|null} error
 * @property {string} sessionId
 * @property {boolean} showHistory
 */

// Initial State
const generateSessionId = () => Date.now().toString();

const initialState = {
    phase: "IDLE",
    messages: [],
    executionPlan: null,
    activeAgent: "Executive", // Default Primary
    error: null,
    sessionId: generateSessionId(),
    sessionId: generateSessionId(),
    showHistory: false,
    thoughtStream: [] // New V4.6 Thought Stream
};

class SovereignStore {
    constructor() {
        this.state = initialState;
        this.listeners = new Set();
        this.thoughtBuffer = [];
        this.flushTimer = null;
    }

    getState() {
        return this.state;
    }

    subscribe(listener) {
        this.listeners.add(listener);
        return () => this.listeners.delete(listener);
    }

    /**
     * @param {Partial<ChatState> | (state: ChatState) => Partial<ChatState>} partial
     */
    setState(partial) {
        const nextPartial = typeof partial === 'function' ? partial(this.state) : partial;

        // Strict Phase Separation & Guardrails
        if (nextPartial.phase && nextPartial.phase !== this.state.phase) {
            this._validateTransition(this.state.phase, nextPartial.phase);
        }

        this.state = { ...this.state, ...nextPartial };
        this._notify();
    }

    _notify() {
        for (const listener of this.listeners) {
            listener();
        }
    }

    /**
     * LAW 2: Phase transitions MUST be explicit and traceable
     * @param {ChatPhase} current 
     * @param {ChatPhase} next 
     */
    _validateTransition(current, next) {
        // Allowed Transitions Map
        const allowed = {
            "IDLE": ["BRAINSTORM", "ERROR"],
            "BRAINSTORM": ["READY", "REFINEMENT", "IDLE", "ERROR"], // Added IDLE for Chat Mode bypass
            "REFINEMENT": ["BRAINSTORM", "ERROR"], // Loop back to brainstorm for re-planning
            "READY": ["REFINEMENT", "EXECUTING", "IDLE", "ERROR"], // IDLE allowed for reset
            "EXECUTING": ["STREAMING", "ERROR"],
            "STREAMING": ["COMPLETED", "ERROR"],
            "COMPLETED": ["IDLE", "BRAINSTORM", "ERROR"], // Can stay completed or start new
            "ERROR": ["IDLE", "BRAINSTORM"] // Reset from error
        };

        if (!allowed[current]?.includes(next)) {
            console.error(`[SovereignStore] ILLEGAL PHASE TRANSITION: ${current} -> ${next}`);
            throw new Error(`Illegal phase transition: ${current} -> ${next}`);
        }
    }

    // Actions
    reset() {
        this.setState({
            ...initialState,
            sessionId: generateSessionId() // New ID for new session
        });
    }

    setPhase(phase) {
        this.setState({ phase });
    }

    async addMessage(msg) {
        // Update State
        this.setState(prev => ({
            messages: [...prev.messages, msg]
        }));

        // V4.9 PERSISTENCE (Auto-Save)
        try {
            const { sessionId, messages } = this.state;

            // 1. Save Message linked to Session
            await storage.saveMessage({ ...msg, sessionId });

            // 2. Update Session Metadata (Title, Preview, UpdatedAt)
            // Heuristic for Title: First user message or "New Chat"
            const firstUserMsg = messages.find(m => m.role === 'user') || msg;
            const title = firstUserMsg.role === 'user' ? firstUserMsg.content.slice(0, 40) + "..." : "New Session";
            const preview = msg.content.slice(0, 50);

            await storage.saveSession({
                id: sessionId,
                title,
                preview,
                updatedAt: new Date().toISOString()
            });

        } catch (e) {
            console.error("[SovereignStore] Auto-Save Failed:", e);
        }
    }

    setPlan(plan) {
        this.setState({ executionPlan: plan });
    }

    setError(error) {
        this.setState({ phase: "ERROR", error });
    }

    toggleHistory() {
        this.setState(s => ({ showHistory: !s.showHistory }));
    }

    loadSession(messages, sessionId) {
        this.setState({
            messages,
            sessionId,
            phase: "IDLE",
            executionPlan: null,
            error: null,
            error: null,
            showHistory: false,
            thoughtStream: []
        });
    }

    addThought(content) {
        this.thoughtBuffer.push({ content, timestamp: Date.now() });

        if (!this.flushTimer) {
            this.flushTimer = setTimeout(() => {
                if (this.thoughtBuffer.length > 0) {
                    this.setState(s => ({
                        thoughtStream: [...s.thoughtStream, ...this.thoughtBuffer]
                    }));
                    this.thoughtBuffer = [];
                }
                this.flushTimer = null;
            }, 100); // Batch updates every 100ms
        }
    }

    clearThoughts() {
        this.setState({ thoughtStream: [] });
        this.thoughtBuffer = []; // Clear buffer too
    }
}

// Singleton Instance
export const chatStore = new SovereignStore();

// React Hook Adapter
export const useChatStore = () => {
    return useSyncExternalStore(
        chatStore.subscribe.bind(chatStore),
        chatStore.getState.bind(chatStore)
    );
};
