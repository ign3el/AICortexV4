import React, { useEffect } from 'react';
import { Folder, File, FileCode, FileJson, ChevronRight, ChevronDown, Plus, MoreVertical } from 'lucide-react';
import { useFileStore, useEditorStore } from '../../lib/ideStore';

// Recursive Tree Node Component
const FileNode = ({ node, depth = 0 }) => {
    const { toggleFolder } = useFileStore();
    const { openFile, activeTab } = useEditorStore();

    const handleToggle = (e) => {
        e.stopPropagation();
        if (node.type === 'folder') {
            toggleFolder(node.id);
        } else {
            openFile(node.path);
        }
    };

    const isSelected = activeTab === node.path;
    const paddingLeft = `${depth * 12 + 12}px`;

    return (
        <div>
            <div
                onClick={handleToggle}
                className={`
                    flex items-center gap-2 py-1 px-2 cursor-pointer select-none text-xs font-mono transition-colors
                    ${isSelected ? 'bg-white/10 text-white border-l-2 border-[#00f3ff]' : 'text-white/50 hover:text-white hover:bg-white/5'}
                `}
                style={{ paddingLeft }}
            >
                {node.type === 'folder' && (
                    <span className="opacity-70">
                        {node.isOpen ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
                    </span>
                )}
                {node.type === 'file' && <span className="w-3" />} {/* Spacer */}

                {node.type === 'folder' ? (
                    <Folder size={14} className="text-blue-400" />
                ) : (
                    <FileIcon name={node.name} />
                )}

                <span className="truncate">{node.name}</span>
            </div>

            {node.type === 'folder' && node.isOpen && node.children && (
                <div>
                    {node.children.map((child) => (
                        <FileNode key={child.id} node={child} depth={depth + 1} />
                    ))}
                </div>
            )}
        </div>
    );
};

const FileIcon = ({ name }) => {
    if (name.endsWith('.jsx') || name.endsWith('.js')) return <FileCode size={14} className="text-yellow-400" />;
    if (name.endsWith('.css')) return <FileCode size={14} className="text-blue-300" />;
    if (name.endsWith('.json')) return <FileJson size={14} className="text-orange-400" />;
    return <File size={14} className="text-white/40" />;
};

export const FileExplorerPane = () => {
    const { fileTree, initializeMockData } = useFileStore();

    useEffect(() => {
        // Initialize with default data if empty
        if (!fileTree || fileTree.length === 0) {
            initializeMockData();
        }
    }, [fileTree, initializeMockData]);

    return (
        <div className="flex flex-col h-full bg-[#050510] border-r border-white/10 select-none">
            {/* Header */}
            <div className="p-3 border-b border-white/10 flex items-center justify-between bg-white/5">
                <span className="text-[10px] uppercase font-bold tracking-widest text-[#00f3ff]">Explorer</span>
                <div className="flex gap-2">
                    <button className="text-white/40 hover:text-white"><Plus size={14} /></button>
                    <button className="text-white/40 hover:text-white"><MoreVertical size={14} /></button>
                </div>
            </div>

            {/* Tree */}
            <div className="flex-1 overflow-y-auto py-2">
                {fileTree.map((node) => (
                    <FileNode key={node.id} node={node} />
                ))}
            </div>
        </div>
    );
};
