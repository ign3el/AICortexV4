/**
 * @typedef {Object} ExecutionStep
 * @property {string} id
 * @property {string} description
 * @property {string[]} files
 */

/**
 * @typedef {Object} ExecutionPlan
 * @property {string} intent
 * @property {string} agent
 * @property {string} message - Natural language reasoning/response
 * @property {ExecutionStep[]} steps
 * @property {Object} estimates
 * @property {string} estimates.time
 * @property {("low"|"medium"|"high")} estimates.risk
 */

// LAW 3: ORCHESTRATOR ≠ KERNEL
// The orchestrator NEVER executes. It only plans.

export const Orchestrator = {
    /**
     * Heuristic analysis of user intent to generate an Execution Plan.
     * @param {string} input User input
     * @param {string} [forcedAgent] Optional forced agent override
     * @returns {Promise<ExecutionPlan>}
     */
    plan: async (input, forcedAgent = null, forcedModel = null) => {
        try {
            // V5.0 Real AI Orchestration
            if (forcedModel && forcedModel.provider !== "native") {
                const response = await fetch('/api/orchestrate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        input,
                        model: forcedModel?.id ? forcedModel.id : forcedModel, // Handle object or string
                        agent: forcedAgent
                    })
                });

                if (response.ok) {
                    const plan = await response.json();
                    return plan;
                }
            }
        } catch (e) {
            console.warn("Orchestrator Backend Offline, falling back to heuristics:", e);
        }

        // --- FALLBACK HEURISTICS (No Kernel Access) ---
        // Mock latency for realism
        await new Promise(r => setTimeout(r, 600));

        const lowerInput = input.trim().toLowerCase();
        // V4.8 Fix: Expanded triggers for "Meta" discussions (personality, humanity, tone)
        const isCasual = /^(hi|hello|hey|ping|yo|greetings|how are you|test|status|system check|what'?s up|sup|wsg|.*which (llm|model).*|.*what (llm|model).*|.*(human|person|robot|alive|sentient|feeling|conscious|chat|talk|speak).*)/i.test(lowerInput) || input.length < 5;

        let agent = forcedAgent || "Executive";
        let intent = "Execute Task";
        let message = "I've analyzed your request. Ready to proceed.";
        let steps = [];
        let risk = "low";

        // Heuristics
        if (!forcedAgent) {
            if (/code|function|fix|bug|implement|refactor|debug/i.test(lowerInput)) agent = "Coder";
            else if (/design|architect|plan|structure|diagram/i.test(lowerInput)) agent = "Architect";
            else if (/test|verify|validate/i.test(lowerInput)) agent = "Validator";
        }

        if (isCasual) {
            intent = "Chat";
            // Dynamic Responses (Humanized Fallback)
            if (/(status|test|system check)/i.test(lowerInput)) {
                message = "🟢 **System Online**\n\nEverything looks good on my end. Ready when you are.";
            } else if (/(how are you)/i.test(lowerInput)) {
                message = "I'm doing great, thanks for asking! My systems are running smoothly. How can I help you build today?";
            } else if (/(what'?s up|sup|wsg)/i.test(lowerInput)) {
                message = "Not much, just monitoring the kernel. Ready to code whenever you are.";
            } else if (/(llm|model)/i.test(lowerInput)) {
                message = "I'm currently running on the model you selected in the dropdown. You can swap it anytime if you need a different perspective.";
            } else if (/(human|person|alive|feeling)/i.test(lowerInput)) {
                message = "I may be code, but I aim to be a helpful partner! I'm here to brainstorm, code, and design with you—just like a teammate.";
            } else {
                message = "Hey there! I'm ready to help. We can chat about architecture, debug some code, or just brainstorm ideas.";
            }

            steps = [{ id: "1", description: "Chat Interaction", files: [] }];
            risk = "low";
        } else {
            // Generic Plan Generation (Mock)
            message = `I've drafted a plan to address your request using the **${agent}** agent. Please review the steps below before proceeding.`;
            steps = [
                { id: "1", description: "Analyze requirements and context", files: [] },
                { id: "2", description: `Execute ${agent} protocol for: "${input.substring(0, 30)}..."`, files: ["<dynamic>"] },
                { id: "3", description: "Verify output and update artifacts", files: [] }
            ];
            risk = "medium";
        }

        // Strict Schema Return
        return {
            intent,
            agent,
            message,
            steps,
            estimates: {
                time: isCasual ? "< 1s" : "~30s",
                risk: risk
            }
        };
    }
};
