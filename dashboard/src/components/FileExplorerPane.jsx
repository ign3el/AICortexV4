import React from 'react';
import { Folder, FileCode, File, ChevronRight, ChevronDown, Settings, FileJson } from 'lucide-react';

const FileTreeItem = ({ name, type, depth = 0, active = false, expanded = false }) => {
    return (
        <div
            className={`flex items-center gap-2 py-1.5 px-3 cursor-pointer transition-colors group
                ${active ? 'bg-white/10 text-white border-l-2 border-[var(--color-primary)]' : 'text-white/60 hover:bg-white/5 hover:text-white'}
            `}
            style={{ paddingLeft: `${depth * 12 + 12}px` }}
        >
            {type === 'folder' && (
                expanded
                    ? <ChevronDown className="w-3 h-3 text-white/40" />
                    : <ChevronRight className="w-3 h-3 text-white/40" />
            )}
            {type === 'file' && <div className="w-3" />} {/* Spacer */}

            {type === 'folder' && <Folder className="w-3.5 h-3.5 text-blue-400" />}
            {type === 'file' && name.endsWith('.js') && <FileCode className="w-3.5 h-3.5 text-yellow-400" />}
            {type === 'file' && name.endsWith('.css') && <FileCode className="w-3.5 h-3.5 text-blue-300" />}
            {type === 'file' && name.endsWith('.json') && <FileJson className="w-3.5 h-3.5 text-orange-400" />}
            {type === 'file' && !name.includes('.') && <File className="w-3.5 h-3.5 text-white/40" />}

            <span className="text-xs font-mono truncate">{name}</span>
        </div>
    );
};

export const FileExplorerPane = () => {
    return (
        <div className="flex flex-col h-full bg-[#050510]/90 backdrop-blur-xl border-r border-white/5">
            {/* Header */}
            <div className="p-4 border-b border-white/5 flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-widest text-text-dim">Files</span>
                <Settings className="w-3.5 h-3.5 text-white/20 hover:text-white cursor-pointer" />
            </div>

            {/* Tree */}
            <div className="flex-1 overflow-y-auto py-2">
                <FileTreeItem name="src" type="folder" expanded={true} depth={0} />
                <FileTreeItem name="components" type="folder" expanded={true} depth={1} />
                <FileTreeItem name="App.js" type="file" depth={2} active={true} />
                <FileTreeItem name="Header.tsx" type="file" depth={2} />
                <FileTreeItem name="Styles.css" type="file" depth={2} />
                <FileTreeItem name="lib" type="folder" depth={1} />
                <FileTreeItem name="package.json" type="file" depth={0} />
            </div>

            {/* User Profile / Footer (Matches screenshot) */}
            <div className="p-4 border-t border-white/5">
                <div className="w-6 h-6 rounded-full bg-gradient-to-tr from-purple-500 to-blue-500 opacity-80" />
            </div>
        </div>
    );
};
