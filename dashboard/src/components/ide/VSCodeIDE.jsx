import React, { useEffect, useRef, useState } from 'react';
import { ChatPanel } from '../sovereign-chat/ChatPanel';
import { useAppStore } from '../stores/appStore';
import { Maximize2, Minimize2, ExternalLink } from 'lucide-react';

export function VSCodeIDE() {
    const { rightPaneWidth, setRightPaneWidth } = useAppStore();
    const [isVscodeLoading, setIsVscodeLoading] = useState(true);
    const [activeFile, setActiveFile] = useState(null);
    const iframeRef = useRef(null);

    // Initialize layout
    useEffect(() => {
        // Set a healthy default for the chat pane in this view
        if (rightPaneWidth < 400) {
            setRightPaneWidth(450);
        }
    }, []);

    // Handle iframe messages (Future: Context Tracking)
    useEffect(() => {
        const handleMessage = (event) => {
            // Validate origin for security
            if (event.origin !== 'http://localhost:8080') return;

            if (event.data.type === 'vscode-context') {
                setActiveFile(event.data.file);
                console.log('Orchestrator Context Updated:', event.data.file);
            }
        };

        window.addEventListener('message', handleMessage);
        return () => window.removeEventListener('message', handleMessage);
    }, []);

    const handleIframeLoad = () => {
        setIsVscodeLoading(false);

        // Initial setup commands to code-server
        if (iframeRef.current) {
            const vscode = iframeRef.current.contentWindow;
            // Examples of commands we can send via postMessage bridge
            // vscode.postMessage({ type: 'vscode-command', command: 'workbench.action.customizeLayout', args: { activityBar: { visible: false } } }, '*');
        }
    };

    return (
        <div className="flex flex-1 h-full overflow-hidden animate-in fade-in duration-500">
            {/* Left/Center Section: VS Code Iframe */}
            <div className="flex-1 flex flex-col min-w-0 relative group">
                {isVscodeLoading && (
                    <div className="absolute inset-0 z-50 flex flex-col items-center justify-center bg-sovereign-bg gap-4">
                        <div className="w-12 h-12 border-4 border-sovereign-cyan/20 border-t-sovereign-cyan rounded-full animate-spin" />
                        <span className="text-[10px] font-bold uppercase tracking-[0.2em] text-sovereign-cyan animate-pulse">
                            Initializing VS Code Workbench
                        </span>
                    </div>
                )}

                <div className="flex-1 relative overflow-hidden border-r border-white/5 bg-black">
                    <iframe
                        ref={iframeRef}
                        src="http://localhost:8080"
                        className="w-full h-full border-none"
                        onLoad={handleIframeLoad}
                        title="VS Code"
                        /* Robust permissions for VS Code Web / code-server */
                        allow="clipboard-read; clipboard-write; fullscreen; cross-origin-isolated; display-capture; camera; microphone; geolocation; hid; usb; bluetooth; serial; accelerometer; gyroscope; magnetometer; ambient-light-sensor; battery; browsing-topics; local-fonts; storage-access;"
                    />

                    {/* User Activation Overlay: Resolves "User activation is required to request permissions" */}
                    {!isVscodeLoading && (
                        <div
                            className="absolute inset-0 z-10 pointer-events-none flex items-start justify-center pt-8"
                            id="vscode-activation-hint"
                        >
                            <div className="px-4 py-2 bg-sovereign-cyan/10 backdrop-blur-md border border-sovereign-cyan/20 rounded-full text-[9px] font-bold uppercase tracking-widest text-sovereign-cyan pointer-events-auto cursor-pointer hover:bg-sovereign-cyan/20 transition-all shadow-[0_0_20px_rgba(0,243,255,0.1)]"
                                onClick={(e) => {
                                    e.currentTarget.parentElement.style.display = 'none';
                                    iframeRef.current.focus();
                                }}
                            >
                                ⚡ Click to Activate IDE Sync
                            </div>
                        </div>
                    )}

                    {/* Hover HUD for quick actions */}
                    <div className="absolute top-4 left-4 flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity duration-300 z-20">
                        <button
                            onClick={() => window.open('http://localhost:8080', '_blank')}
                            className="p-2 bg-black/60 hover:bg-black/80 backdrop-blur-md rounded-lg border border-white/10 text-white/60 hover:text-sovereign-cyan transition-all"
                            title="Open in New Tab"
                        >
                            <ExternalLink size={14} />
                        </button>
                    </div>
                </div>
            </div>

            {/* Right Section: Sovereign Chat */}
            <div
                style={{ width: `${rightPaneWidth}px` }}
                className="flex-shrink-0 flex flex-col min-h-0 bg-[#0a0e1a] border-l border-white/5 shadow-2xl z-10"
            >
                {/* Context Header */}
                <div className="px-6 py-3 border-b border-white/5 bg-white/5 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                        <div className="w-1.5 h-1.5 rounded-full bg-sovereign-cyan shadow-[0_0_8px_rgba(0,243,255,0.5)]" />
                        <span className="text-[10px] font-bold uppercase tracking-widest text-white/60">
                            Sovereign Orchestration
                        </span>
                    </div>
                    {activeFile && (
                        <div className="px-2 py-0.5 rounded bg-sovereign-cyan/10 border border-sovereign-cyan/20 text-[9px] font-mono text-sovereign-cyan animate-in slide-in-from-right-2 duration-300">
                            CONTEXT: {activeFile.split('/').pop()}
                        </div>
                    )}
                </div>

                <div className="flex-1 overflow-hidden">
                    <ChatPanel />
                </div>
            </div>
        </div>
    );
}
