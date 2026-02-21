import useNeuralLinkStore from '../stores/NeuralLinkStore';

const API_BASE = 'http://127.0.0.1:8888';

export const kernelService = {
    // ... existing methods ...

    /**
     * Connects to the High-Frequency Kernel Neural Link.
     * Uses SSE (Server-Sent Events) for real-time telemetry.
     */
    connectNeuralLink: () => {
        console.log("🔌 NEURAL LINK: Initiating connection...");

        // Check if EventSource is available
        if (!window.EventSource) {
            console.error("❌ NEURAL LINK: EventSource not supported via browser.");
            return null;
        }

        const eventSource = new EventSource(`${API_BASE}/api/events`); // Fixed: Use correct SSE endpoint

        eventSource.onopen = () => {
            console.log("🟢 NEURAL LINK: Connected.");
            useNeuralLinkStore.getState().setConnectionStatus(true);
        };

        eventSource.onmessage = (e) => {
            try {
                const payload = JSON.parse(e.data);

                // Standardize Event Format
                const standardizedEvent = {
                    id: crypto.randomUUID(),
                    timestamp: new Date().toISOString(),
                    type: payload.event || 'log', // thought, answer, log, error
                    source: payload.source || 'kernel',
                    content: payload.data || payload.message || JSON.stringify(payload),
                    metadata: payload.metadata || {}
                };

                useNeuralLinkStore.getState().addEvent(standardizedEvent);
            } catch (err) {
                // console.warn("⚠️ NEURAL LINK: Parse error", err);
            }
        };

        eventSource.onerror = (e) => {
            console.log("🔴 NEURAL LINK: Disconnected.", e);
            useNeuralLinkStore.getState().setConnectionStatus(false);
            eventSource.close();

            // Auto-reconnect logic could go here
        };

        return eventSource;
    },

    // Legacy REST methods
    async getAgents() {
        const res = await axios.get(`${API_BASE}/api/agents`);
        return res.data;
    },

    async runAgent(payload) {
        const res = await axios.post(`${API_BASE}/run/agent`, payload);
        return res.data;
    }
};
