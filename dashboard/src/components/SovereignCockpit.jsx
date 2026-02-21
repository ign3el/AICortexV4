import { useEffect, useState } from 'react';
import { useAppStore } from './stores/appStore';
import { kernelService } from './services/kernelService';
import { FileExplorer } from './FileExplorer/FileExplorer';
import { MonacoEditorPanel } from './Editor/MonacoEditorPanel';
import { ChatPanel } from './sovereign-chat/ChatPanel';
import { StatusBar } from './sovereign-chat/StatusBar';
import {
    Grip, Plus, MessageSquare, History,
    Code, Layout, Terminal, Bot, Settings,
    ChevronLeft, ChevronRight, Sparkles, TerminalSquare
} from 'lucide-react';
import { VSCodeIDE } from './ide/VSCodeIDE';

export function SovereignCockpit() {
    const {
        kernelStatus,
        setKernelStatus,
        setModelsConfig,
        setAgents,
        leftPaneWidth,
        rightPaneWidth,
        setLeftPaneWidth,
        setRightPaneWidth,
        sessionId,
        sessions,
        createNewSession,
        loadSession
    } = useAppStore();

    const [isResizingLeft, setIsResizingLeft] = useState(false);
    const [isResizingRight, setIsResizingRight] = useState(false);
    const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
    const [showHistory, setShowHistory] = useState(false);
    const [activeView, setActiveView] = useState('chat'); // 'chat' | 'editor' | 'terminal' | 'agents' | 'vscode-ide'

    // Initialize: Check kernel health and load config
    useEffect(() => {
        const initialize = async () => {
            try {
                const health = await kernelService.checkHealth();
                setKernelStatus({
                    status: health.online ? 'online' : 'offline',
                    lastSeen: health.online ? new Date() : undefined,
                });

                if (health.online) {
                    const modelsConfig = await kernelService.getModelsConfig();
                    setModelsConfig(modelsConfig);

                    const agents = await kernelService.getAgents();
                    setAgents(agents);
                }
            } catch (error) {
                console.error('Initialization error:', error);
                setKernelStatus({ status: 'offline' });
            }
        };

        initialize();

        const interval = setInterval(async () => {
            const health = await kernelService.checkHealth();
            setKernelStatus({
                status: health.online ? 'online' : 'offline',
                lastSeen: health.online ? new Date() : undefined,
            });
        }, 10000);

        return () => clearInterval(interval);
    }, [setKernelStatus, setModelsConfig, setAgents]);

    // Handle mouse move for resizing
    useEffect(() => {
        const handleMouseMove = (e) => {
            if (isResizingLeft) {
                const sidebarOffset = sidebarCollapsed ? 64 : 256;
                const newWidth = Math.max(150, Math.min(600, e.clientX - sidebarOffset));
                setLeftPaneWidth(newWidth);
            }
            if (isResizingRight) {
                const newWidth = Math.max(300, Math.min(1200, window.innerWidth - e.clientX));
                setRightPaneWidth(newWidth);
            }
        };

        const handleMouseUp = () => {
            setIsResizingLeft(false);
            setIsResizingRight(false);
        };

        if (isResizingLeft || isResizingRight) {
            document.addEventListener('mousemove', handleMouseMove);
            document.addEventListener('mouseup', handleMouseUp);
        }

        return () => {
            document.removeEventListener('mousemove', handleMouseMove);
            document.removeEventListener('mouseup', handleMouseUp);
        };
    }, [isResizingLeft, isResizingRight, setLeftPaneWidth, setRightPaneWidth, sidebarCollapsed]);

    // View focus logic
    const focusView = (view) => {
        setActiveView(view);
        if (view === 'editor') {
            setRightPaneWidth(300); // Shrink chat to focus editor
            setLeftPaneWidth(250);
        } else if (view === 'chat') {
            setRightPaneWidth(600); // Focus chat
        } else if (view === 'vscode-ide') {
            setSidebarCollapsed(true); // Zen Mode: Auto-collapse sidebar
        }
    };

    return (
        <div className="h-full w-full flex bg-transparent overflow-hidden text-white font-sans selection:bg-sovereign-cyan/30">
            {/* 1. IDE VERTICAL SIDEBAR (Functional) */}
            <aside className={`flex flex-col border-r border-white/5 bg-black/40 backdrop-blur-xl transition-all duration-300 ${sidebarCollapsed ? 'w-16' : 'w-64'} z-30`}>
                <div className="p-4 flex items-center justify-between overflow-hidden">
                    <div className={`flex items-center gap-2 transition-opacity duration-300 ${sidebarCollapsed ? 'opacity-0 w-0' : 'opacity-100'}`}>
                        <Sparkles className="w-5 h-5 text-sovereign-cyan animate-pulse shrink-0" />
                        <span className="text-xs font-bold uppercase tracking-widest text-white/80 whitespace-nowrap">Sovereign IDE</span>
                    </div>
                    <button onClick={() => setSidebarCollapsed(!sidebarCollapsed)} className="p-1.5 hover:bg-white/10 rounded-lg transition-colors text-white/40">
                        {sidebarCollapsed ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}
                    </button>
                </div>

                <div className="flex-1 overflow-y-auto px-2 py-4 space-y-6 no-scrollbar">
                    {/* Navigation Categories */}
                    <div className="space-y-4">
                        {!sidebarCollapsed && <div className="px-3 text-[10px] font-bold text-white/20 uppercase tracking-[0.2em]">Workspace</div>}
                        <div className="space-y-1">
                            {[
                                { id: 'chat', icon: MessageSquare, label: 'Chat' },
                                { id: 'editor', icon: Code, label: 'Editor' },
                                { id: 'vscode-ide', icon: TerminalSquare, label: 'VSCODE IDE' },
                                { id: 'terminal', icon: Terminal, label: 'Terminal' },
                                { id: 'agents', icon: Bot, label: 'Agents' },
                            ].map((item) => (
                                <button
                                    key={item.id}
                                    onClick={() => focusView(item.id)}
                                    className={`w-full flex items-center gap-3 p-3 rounded-xl transition-all ${activeView === item.id ? 'bg-sovereign-cyan/15 text-sovereign-cyan shadow-glow-cyan border border-sovereign-cyan/40 animate-pulse' : 'text-white/40 hover:bg-white/5 hover:text-white/60 hover:shadow-glass'}`}
                                >
                                    <item.icon className={`w-5 h-5 ${activeView === item.id ? 'animate-glow-pulse' : ''}`} />
                                    {!sidebarCollapsed && <span className="text-xs font-medium">{item.label}</span>}
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* History Popover / List */}
                    {!sidebarCollapsed && (
                        <div className="space-y-3 px-1">
                            <div className="px-3 text-[10px] font-bold text-white/20 uppercase tracking-[0.2em]">Recent Sessions</div>
                            <div className="space-y-1 max-h-64 overflow-y-auto pr-1 custom-scrollbar">
                                {sessions.length === 0 ? (
                                    <div className="px-3 py-2 text-[10px] italic text-white/20">No history yet</div>
                                ) : (
                                    sessions.slice().reverse().map((session) => (
                                        <button
                                            key={session.id}
                                            onClick={() => loadSession(session.id)}
                                            className={`w-full text-left p-2.5 rounded-lg text-[10px] transition-all truncate hover:bg-white/5 border border-transparent ${sessionId === session.id ? 'text-sovereign-cyan bg-sovereign-cyan/5 border-sovereign-cyan/20' : 'text-white/40'}`}
                                        >
                                            <div className="font-bold mb-0.5">{session.title || 'New Conversation'}</div>
                                            <div className="opacity-40 text-[9px]">{new Date(session.timestamp).toLocaleTimeString()}</div>
                                        </button>
                                    ))
                                )}
                            </div>
                        </div>
                    )}
                </div>

                <div className="p-4 border-t border-white/5">
                    <button className="group w-full flex items-center gap-3 p-3 rounded-xl text-white/30 hover:text-white hover:bg-white/5 transition-all">
                        <Settings className="w-5 h-5 group-hover:rotate-45 transition-transform duration-500" />
                        {!sidebarCollapsed && <span className="text-xs font-medium">Core Settings</span>}
                    </button>
                </div>
            </aside>

            {/* 2. MAIN HUB */}
            <div className={`flex-1 flex flex-col min-w-0 bg-transparent`}>
                {/* Header HUD & COMMAND STRIP - Hidden in VSCODE IDE Zen Mode */}
                {activeView !== 'vscode-ide' && (
                    <header className="flex flex-col border-b border-white/5 bg-black/40 backdrop-blur-xl shrink-0 z-20">
                        <div className="flex items-center justify-between px-6 py-4">
                            <div className="flex items-center gap-4">
                                <div className="px-3 py-1.5 bg-white/5 rounded-full border border-white/10 flex items-center gap-2.5 shadow-inner">
                                    <div className={`w-2 h-2 rounded-full ${kernelStatus.status === 'online' ? 'bg-green-500 shadow-[0_0_10px_rgba(34,197,94,0.8)]' : 'bg-red-500 animate-pulse shadow-[0_0_10px_rgba(239,68,68,0.8)]'}`} />
                                    <span className="text-[10px] font-bold tracking-widest text-white/50 uppercase">
                                        {kernelStatus.status === 'online' ? 'Sovereign Online' : 'Kernel Offline'}
                                    </span>
                                </div>
                                <div className="h-4 w-[1px] bg-white/10" />
                                <div className="flex items-center gap-2 text-[10px] text-white/30 font-mono tracking-tighter bg-white/5 px-2 py-0.5 rounded border border-white/5">
                                    <span className="opacity-50">TRACE_ID:</span>
                                    <span className="text-sovereign-cyan">{sessionId.substring(0, 12)}</span>
                                </div>
                            </div>
                            <StatusBar />
                        </div>

                        {/* HORIZONTAL COMMAND STRIP (V5.7.1) */}
                        <div className="flex items-center gap-3 px-6 pb-4">
                            <button
                                onClick={createNewSession}
                                className="flex items-center gap-2 px-4 py-2 rounded-lg bg-sovereign-cyan text-black text-[10px] font-bold uppercase tracking-widest hover:brightness-110 active:scale-95 transition-all shadow-[0_0_15px_rgba(0,243,255,0.3)]"
                            >
                                <Plus size={14} /> New Brainstorm
                            </button>
                            <button
                                onClick={() => setShowHistory(!showHistory)}
                                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-[10px] font-bold uppercase tracking-widest border transition-all ${showHistory ? 'bg-white/10 border-white/20 text-white' : 'bg-transparent border-white/10 text-white/40 hover:bg-white/5 hover:text-white/60'}`}
                            >
                                <History size={14} /> Journey Logs
                            </button>
                            <div className="h-6 w-[1px] bg-white/5 mx-1" />
                            <div className="flex gap-1 overflow-x-auto no-scrollbar">
                                {['Overview', 'Architecture', 'Security', 'Deployment'].map(link => (
                                    <button
                                        key={link}
                                        className="px-4 py-1.5 text-[10px] font-bold uppercase tracking-widest text-white/20 hover:text-white/60 hover:bg-white/5 rounded-md transition-all whitespace-nowrap"
                                    >
                                        {link}
                                    </button>
                                ))}
                            </div>
                        </div>
                    </header>
                )}

                {/* PANORAMIC PANES */}
                <div className={`flex-1 flex overflow-hidden min-h-0 relative ${activeView === 'vscode-ide' ? 'p-0' : 'p-2 gap-2 bg-black/10'}`}>
                    {activeView === 'vscode-ide' ? (
                        <VSCodeIDE />
                    ) : (
                        <>
                            {/* Left Pane: Files */}
                            <div style={{ width: `${leftPaneWidth}px` }} className={`flex-shrink-0 flex flex-col min-h-0 glass-panel border-none rounded-2xl overflow-hidden bg-black/40 shadow-2xl transition-all duration-500 ${activeView === 'editor' ? 'opacity-50 grayscale-[0.5]' : ''}`}>
                                <FileExplorer />
                            </div>

                            {/* Resizer 1 */}
                            <div
                                className="w-1 cursor-col-resize hover:bg-sovereign-cyan/40 transition-colors relative group shrink-0 z-10"
                                onMouseDown={() => setIsResizingLeft(true)}
                            >
                                <div className="absolute inset-y-1/2 left-1/2 -translate-x-1/2 w-4 h-12 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                                    <Grip className="w-3 h-3 text-sovereign-cyan rotate-90" />
                                </div>
                            </div>

                            {/* Center Pane: Monaco */}
                            <div className={`flex-1 min-w-0 flex flex-col min-h-0 glass-panel border-none rounded-2xl overflow-hidden bg-black/20 shadow-2xl transition-all duration-500 ${activeView === 'chat' ? 'opacity-80' : 'z-10'}`}>
                                <MonacoEditorPanel />
                            </div>

                            {/* Resizer 2 */}
                            <div
                                className="w-1 cursor-col-resize hover:bg-sovereign-cyan/40 transition-colors relative group shrink-0 z-10"
                                onMouseDown={() => setIsResizingRight(true)}
                            >
                                <div className="absolute inset-y-1/2 left-1/2 -translate-x-1/2 w-4 h-12 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                                    <Grip className="w-3 h-3 text-sovereign-cyan rotate-90" />
                                </div>
                            </div>

                            {/* Right Pane: Chat */}
                            <div style={{ width: `${rightPaneWidth}px` }} className={`flex-shrink-0 flex flex-col min-h-0 glass-panel border-none rounded-2xl overflow-hidden shadow-2xl bg-black/40 z-10 transition-all duration-500 ${activeView === 'chat' ? 'ring-1 ring-sovereign-cyan/20' : ''}`}>
                                <ChatPanel />
                            </div>
                        </>
                    )}
                </div>
            </div>
        </div>
    );
}
