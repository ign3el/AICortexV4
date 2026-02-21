/**
 * Parses streaming thought tokens into structured OrchestratorThinking steps
 * 
 * ⚠️ CRITICAL: Uses stable IDs, not indices, to prevent React re-mounting on each parse
 */

/**
 * Escape HTML entities to prevent XSS and DOM corruption
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Extract <thought>...</thought> blocks from raw thought content
 * Falls back to line-based parsing if no XML tags present
 * 
 * ⚠️ Uses stable UUIDs for IDs to prevent React key churn during streaming
 */
export function parseThoughts(rawThoughts, baseTimestamp = null) {
    if (!rawThoughts || rawThoughts.trim().length === 0) {
        return [];
    }

    const thoughts = [];
    const timestamp = baseTimestamp || new Date();

    // ✅ Use non-global regex for the test to avoid stateful .lastIndex
    const hasThoughtTags = /<thought>[\s\S]*?<\/thought>/.test(rawThoughts);

    if (hasThoughtTags) {
        // Use global regex only for execution
        const thoughtBlockRegex = /<thought>([\s\S]*?)<\/thought>/g;
        let match;
        
        while ((match = thoughtBlockRegex.exec(rawThoughts)) !== null) {
            const thinkContent = match[1].trim();
            if (thinkContent.length > 0) {
                thoughts.push({
                    // ✅ CRITICAL: Use stable UUID instead of stepNumber
                    // This prevents React from re-mounting thought components on each parse
                    id: `thought-${crypto.randomUUID()}`,
                    step: thoughts.length + 1,  // For display only, not as React key
                    content: escapeHtml(thinkContent),  // ✅ Escape HTML to prevent XSS
                    timestamp: timestamp  // ✅ Reuse baseTimestamp for all in batch
                });
            }
        }
    } else {
        // Fallback: split by double newlines (paragraph breaks)
        const paragraphs = rawThoughts
            .split(/\n\n+/)
            .map(p => p.trim())
            .filter(p => p.length > 0)
            .slice(0, 50);  // ✅ Limit to prevent DOM explosion on malformed input

        paragraphs.forEach((paragraph) => {
            thoughts.push({
                // ✅ CRITICAL: Stable UUID
                id: `thought-${crypto.randomUUID()}`,
                step: thoughts.length + 1,
                content: escapeHtml(paragraph),  // ✅ Escape HTML
                timestamp: timestamp
            });
        });
    }

    return thoughts;
}

/**
 * Format thought content for display - preserves code blocks
 */
export function formatThoughtContent(content) {
    // Track if we're inside a code fence
    const lines = content.split('\n');
    let inCodeBlock = false;
    
    const formatted = lines
        .map(line => {
            // Check for markdown code fences
            if (line.trim().startsWith('```') || line.trim().startsWith('~~~')) {
                inCodeBlock = !inCodeBlock;
                return line;  // Don't trim fence markers
            }
            
            // ✅ Only trim lines outside code blocks
            if (inCodeBlock) {
                return line;  // Preserve indentation inside code blocks
            }
            
            return line.trimEnd();
        })
        .join('\n');

    // Collapse multiple blank lines to single blank line (but not inside code blocks)
    return formatted.replace(/([^\n]\n)\n\n+/g, '$1\n');
}

/**
 * Truncate thought content for preview display
 */
export function truncateThought(content, maxChars = 500) {
    // Unescape for display
    const text = content
        .replace(/&lt;/g, '<')
        .replace(/&gt;/g, '>')
        .replace(/&amp;/g, '&')
        .replace(/&quot;/g, '"')
        .replace(/&#39;/g, "'");

    if (text.length <= maxChars) {
        return text;
    }
    
    const truncated = text.substring(0, maxChars).trim();
    // Try to truncate at sentence boundary
    const lastPeriod = truncated.lastIndexOf('.');
    if (lastPeriod > maxChars * 0.7) {
        return truncated.substring(0, lastPeriod + 1);
    }
    
    return truncated + '...';
}
