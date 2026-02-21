import { create } from 'zustand';

// Layout Store: Manages pane sizes, visibility, and layout modes
export const useIDEStore = create((set) => ({
    // Dimensions (percentages)
    leftPaneSize: 20,
    rightPaneSize: 40,
    bottomPaneSize: 25,

    // Visibility
    isLeftPaneVisible: true,
    isRightPaneVisible: true,
    isBottomPaneVisible: true,

    // Actions
    setLeftPaneSize: (size) => set({ leftPaneSize: size }),
    setRightPaneSize: (size) => set({ rightPaneSize: size }),
    setBottomPaneSize: (size) => set({ bottomPaneSize: size }),
    toggleLeftPane: () => set((state) => ({ isLeftPaneVisible: !state.isLeftPaneVisible })),
    toggleRightPane: () => set((state) => ({ isRightPaneVisible: !state.isRightPaneVisible })),
    toggleBottomPane: () => set((state) => ({ isBottomPaneVisible: !state.isBottomPaneVisible })),

    // Drag State
    isDragging: false,
    setDragging: (dragging) => set({ isDragging: dragging }),
}));

// File Store: Manages file tree structure, file contents, and dirty states
export const useFileStore = create((set, get) => ({
    fileTree: [], // Array of file nodes: { id, name, type, path, children?, isOpen? }
    files: {}, // Map of path -> { content, language, isDirty, lastModified }

    setFileTree: (tree) => set({ fileTree: tree }),

    // Update local file content (e.g. from editor)
    updateFileContent: (path, content) => set((state) => ({
        files: {
            ...state.files,
            [path]: {
                ...state.files[path],
                content,
                isDirty: true
            }
        }
    })),

    // Mark file as saved (dirty = false)
    markAsSaved: (path) => set((state) => ({
        files: {
            ...state.files,
            [path]: { ...state.files[path], isDirty: false }
        }
    })),

    // Load file content (e.g. from fetch)
    setFileContent: (path, content) => set((state) => ({
        files: {
            ...state.files,
            [path]: {
                ...state.files[path],
                content,
                isDirty: false
            }
        }
    })),

    // Expand/Collapse folder in tree
    toggleFolder: (nodeId) => set((state) => {
        const toggleNode = (nodes) => nodes.map(node => {
            if (node.id === nodeId) return { ...node, isOpen: !node.isOpen };
            if (node.children) return { ...node, children: toggleNode(node.children) };
            return node;
        });
        return { fileTree: toggleNode(state.fileTree) };
    }),

    // Initial Mock Data
    initializeMockData: () => set({
        fileTree: [
            {
                id: 'root',
                name: 'dashboard',
                type: 'folder',
                isOpen: true,
                children: [
                    {
                        id: 'src',
                        name: 'src',
                        type: 'folder',
                        isOpen: true,
                        children: [
                            { id: 'components', name: 'components', type: 'folder', isOpen: false, children: [] },
                            { id: 'App.jsx', name: 'App.jsx', type: 'file', path: '/src/App.jsx' },
                            { id: 'main.jsx', name: 'main.jsx', type: 'file', path: '/src/main.jsx' },
                        ]
                    },
                    { id: 'package.json', name: 'package.json', type: 'file', path: '/package.json' },
                    { id: 'README.md', name: 'README.md', type: 'file', path: '/README.md' },
                ]
            }
        ],
        files: {
            '/src/App.jsx': { content: 'import React from "react";\n\nexport default function App() {\n  return <h1>Hello Sovereign</h1>;\n}', isDirty: false },
            '/src/main.jsx': { content: 'import React from "react";\nimport ReactDOM from "react-dom/client";\nimport App from "./App";\n\nReactDOM.createRoot(document.getElementById("root")).render(<App />);', isDirty: false },
            '/package.json': { content: '{\n  "name": "dashboard",\n  "version": "1.0.0"\n}', isDirty: false },
            '/README.md': { content: '# Sovereign Dashboard\n\nWelcome to the sovereign control plane.', isDirty: false }
        }
    })
}));

// Editor Store: Manages open tabs, active tab, and cursor positions
export const useEditorStore = create((set) => ({
    openTabs: [], // Array of paths
    activeTab: null,

    openFile: (path) => set((state) => {
        if (!state.openTabs.includes(path)) {
            return { openTabs: [...state.openTabs, path], activeTab: path };
        }
        return { activeTab: path };
    }),

    closeTab: (path) => set((state) => {
        const newTabs = state.openTabs.filter(p => p !== path);
        let newActive = state.activeTab;

        // If closing active tab, switch to the last one
        if (state.activeTab === path) {
            newActive = newTabs.length > 0 ? newTabs[newTabs.length - 1] : null;
        }
        return { openTabs: newTabs, activeTab: newActive };
    }),

    setActiveTab: (path) => set({ activeTab: path }),
}));

// Terminal Store: Manages terminal output and history
export const useTerminalStore = create((set) => ({
    history: [], // Array of command objects { id, cmd, output, timestamp }
    isPlaying: false,

    addEntry: (cmd, output = '') => set((state) => ({
        history: [...state.history, { id: Date.now(), cmd, output, timestamp: new Date() }]
    })),

    appendOutput: (id, text) => set((state) => ({
        history: state.history.map(entry =>
            entry.id === id ? { ...entry, output: entry.output + text } : entry
        )
    })),

    clearTerminal: () => set({ history: [] }),
}));
