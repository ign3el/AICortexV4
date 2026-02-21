import Editor from '@monaco-editor/react';
import { useAppStore } from '../stores/appStore';
import { X, Save } from 'lucide-react';
import { fileService } from '../services/fileService';

export function MonacoEditorPanel() {
  const {
    openTabs,
    activeTabId,
    setActiveTab,
    closeTab,
    updateTabContent,
    markTabDirty,
  } = useAppStore();

  const activeTab = openTabs.find(tab => tab.id === activeTabId);

  const handleEditorChange = (value: string | undefined) => {
    if (activeTabId && value !== undefined) {
      updateTabContent(activeTabId, value);
      markTabDirty(activeTabId, true);
    }
  };

  const handleSave = async () => {
    if (!activeTab) return;
    
    const success = await fileService.writeFile(activeTab.filepath, activeTab.content);
    if (success) {
      markTabDirty(activeTab.id, false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    // Ctrl+S to save
    if (e.ctrlKey && e.key === 's') {
      e.preventDefault();
      handleSave();
    }
  };

  if (openTabs.length === 0) {
    return (
      <div className="glass-panel h-full flex flex-col items-center justify-center text-sovereign-text-dim">
        <div className="text-center">
          <div className="text-6xl mb-4">ðŸ“</div>
          <h3 className="text-lg font-medium mb-2">No file opened</h3>
          <p className="text-sm">Open a file from the explorer to start editing</p>
        </div>
      </div>
    );
  }

  return (
    <div className="glass-panel h-full flex flex-col" onKeyDown={handleKeyDown}>
      {/* Tabs */}
      <div className="flex items-center gap-px border-b border-sovereign-border bg-sovereign-panel-light overflow-x-auto">
        {openTabs.map(tab => (
          <div
            key={tab.id}
            className={`flex items-center gap-2 px-3 py-2 cursor-pointer border-b-2 transition-colors ${
              tab.id === activeTabId
                ? 'bg-sovereign-bg border-sovereign-cyan text-sovereign-text'
                : 'bg-sovereign-panel border-transparent text-sovereign-text-dim hover:bg-sovereign-panel-light hover:text-sovereign-text'
            }`}
            onClick={() => setActiveTab(tab.id)}
          >
            <span className="text-sm whitespace-nowrap">
              {tab.isDirty && <span className="text-sovereign-cyan mr-1">â—</span>}
              {tab.filename}
            </span>
            <button
              onClick={(e) => {
                e.stopPropagation();
                closeTab(tab.id);
              }}
              className="p-0.5 hover:bg-sovereign-border rounded transition-colors"
            >
              <X className="w-3 h-3" />
            </button>
          </div>
        ))}
      </div>

      {/* Editor */}
      <div className="flex-1 relative">
        {activeTab && (
          <>
            <Editor
              height="100%"
              language={activeTab.language}
              value={activeTab.content}
              onChange={handleEditorChange}
              theme="vs-dark"
              options={{
                fontSize: 14,
                fontFamily: "'JetBrains Mono', 'Fira Code', monospace",
                minimap: { enabled: true },
                scrollBeyondLastLine: false,
                automaticLayout: true,
                tabSize: 2,
                renderWhitespace: 'selection',
                cursorBlinking: 'smooth',
                cursorSmoothCaretAnimation: 'on',
                smoothScrolling: true,
              }}
            />
            
            {/* Save Indicator */}
            {activeTab.isDirty && (
              <div className="absolute bottom-4 right-4">
                <button
                  onClick={handleSave}
                  className="btn-primary flex items-center gap-2 shadow-lg"
                >
                  <Save className="w-4 h-4" />
                  Save (Ctrl+S)
                </button>
              </div>
            )}
          </>
        )}
      </div>

      {/* Status Bar */}
      {activeTab && (
        <div className="flex items-center justify-between px-4 py-2 border-t border-sovereign-border bg-sovereign-panel text-xs text-sovereign-text-dim">
          <div className="flex items-center gap-4">
            <span>{activeTab.language}</span>
            <span>{activeTab.filepath}</span>
          </div>
          <div className="flex items-center gap-4">
            {activeTab.isDirty && (
              <span className="text-sovereign-cyan">â— Unsaved changes</span>
            )}
            <span>Lines: {activeTab.content.split('\n').length}</span>
          </div>
        </div>
      )}
    </div>
  );
}
