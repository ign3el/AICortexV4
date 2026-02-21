import React, { useEffect } from 'react';
import Editor, { useMonaco } from '@monaco-editor/react';
import { useEditorStore, useFileStore } from '../../lib/ideStore';
import { X, FileCode, FileJson, File } from 'lucide-react';

export const EditorPane = () => {
    const { activeTab, openTabs, closeTab, setActiveTab } = useEditorStore();
    const { files, updateFileContent } = useFileStore();

    const activeFile = activeTab ? files[activeTab] : null;

    const handleEditorChange = (value) => {
        if (activeTab) {
            updateFileContent(activeTab, value);
        }
    };

    // Determine language from extension
    const getLanguage = (path) => {
        if (!path) return 'javascript';
        if (path.endsWith('.json')) return 'json';
        if (path.endsWith('.css')) return 'css';
        if (path.endsWith('.html')) return 'html';
        if (path.endsWith('.md')) return 'markdown';
        return 'javascript';
    };

    if (openTabs.length === 0) {
        return (
            <div className="h-full w-full bg-[#1e1e1e] text-white flex flex-col items-center justify-center select-none">
                <div className="w-16 h-16 bg-white/5 rounded-2xl flex items-center justify-center mb-4">
                    <FileCode className="w-8 h-8 text-white/20" />
                </div>
                <span className="text-white/30 font-mono text-sm">No Open Files</span>
                <p className="text-white/20 text-xs mt-2">Select a file from the explorer</p>
            </div>
        );
    }

    return (
        <div className="h-full w-full bg-[#1e1e1e] flex flex-col overflow-hidden">
            {/* Tab Bar */}
            <div className="flex bg-[#050510] border-b border-black select-none overflow-x-auto no-scrollbar">
                {openTabs.map((path) => {
                    const isActive = path === activeTab;
                    const fileName = path.split('/').pop();
                    const fileData = files[path];

                    return (
                        <div
                            key={path}
                            onClick={() => setActiveTab(path)}
                            className={`
                                flex items-center gap-2 px-3 py-2 text-xs font-mono cursor-pointer border-r border-[#1e1e1e] min-w-[120px] max-w-[200px] hover:bg-[#1e1e1e]
                                ${isActive ? 'bg-[#1e1e1e] text-white border-t-2 border-t-[#00f3ff]' : 'bg-[#050510] text-gray-500'}
                            `}
                        >
                            <span className="truncate flex-1">{fileName}</span>
                            {fileData?.isDirty && <div className="w-1.5 h-1.5 rounded-full bg-yellow-400" />}
                            <button
                                onClick={(e) => { e.stopPropagation(); closeTab(path); }}
                                className="opacity-0 hover:opacity-100 p-0.5 rounded-sm hover:bg-white/10 group-hover:opacity-100"
                            >
                                <X size={12} />
                            </button>
                        </div>
                    );
                })}
            </div>

            {/* Monaco Editor */}
            <div className="flex-1 w-full relative">
                {activeTab && (
                    <Editor
                        key={activeTab} // Force remount on tab switch to ensure clean state (optional, improved perf without it but safer for now)
                        height="100%"
                        theme="vs-dark"
                        path={activeTab}
                        defaultLanguage={getLanguage(activeTab)}
                        defaultValue={activeFile?.content || "// Loading..."}
                        value={activeFile?.content}
                        onChange={handleEditorChange}
                        options={{
                            minimap: { enabled: true },
                            fontSize: 14,
                            wordWrap: 'on',
                            automaticLayout: true,
                            padding: { top: 16 }
                        }}
                    />
                )}
            </div>
        </div>
    );
};
