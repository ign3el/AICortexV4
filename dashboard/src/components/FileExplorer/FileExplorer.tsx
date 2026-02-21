import { useState } from 'react';
import { useAppStore } from '../stores/appStore';
import { fileService } from '../services/fileService';
import type { FileNode } from '../types';
import {
  Folder,
  FolderOpen,
  File,
  ChevronRight,
  ChevronDown,
  Plus,
  FolderPlus,
  RefreshCw
} from 'lucide-react';

export function FileExplorer() {
  const { fileTree, setFileTree, openFile, workspace, setWorkspace } = useAppStore();
  const [expandedFolders, setExpandedFolders] = useState<Set<string>>(new Set());

  const handleOpenFolder = async () => {
    const path = await fileService.openFolder();
    if (path) {
      const tree = await fileService.readDirectory(path);
      setFileTree(tree);
      setWorkspace({
        path,
        name: path.split(/[/\\]/).pop() || path,
        files: tree,
        openTabs: [],
      });
    }
  };

  const handleRefresh = async () => {
    if (workspace?.path) {
      const tree = await fileService.readDirectory(workspace.path);
      setFileTree(tree);
    }
  };

  const toggleFolder = (path: string) => {
    setExpandedFolders(prev => {
      const newSet = new Set(prev);
      if (newSet.has(path)) {
        newSet.delete(path);
      } else {
        newSet.add(path);
      }
      return newSet;
    });
  };

  const handleFileClick = async (node: FileNode) => {
    if (node.type === 'directory') {
      toggleFolder(node.path);
    } else {
      const content = await fileService.readFile(node.path);
      openFile(node.path, content);
    }
  };

  const handleCreateFile = async () => {
    if (!workspace?.path) return;

    const filename = prompt('Enter filename:');
    if (filename) {
      await fileService.createFile(workspace.path, filename);
      handleRefresh();
    }
  };

  const handleCreateFolder = async () => {
    if (!workspace?.path) return;

    const foldername = prompt('Enter folder name:');
    if (foldername) {
      await fileService.createFolder(workspace.path, foldername);
      handleRefresh();
    }
  };

  if (!workspace) {
    return (
      <div className="glass-panel h-full p-4 flex flex-col items-center justify-center">
        <Folder className="w-16 h-16 text-sovereign-text-dim mb-4" />
        <p className="text-sm text-sovereign-text-dim mb-4">No folder opened</p>
        <button onClick={handleOpenFolder} className="btn-primary flex items-center gap-2">
          <FolderOpen className="w-4 h-4" /> Open Folder
        </button>
      </div>
    );
  }

  return (
    <div className="glass-panel h-full flex flex-col">
      {/* Header */}
      <div className="p-3 border-b border-sovereign-border flex items-center justify-between">
        <div>
          <h3 className="font-semibold text-sm">{workspace.name}</h3>
          <p className="text-xs text-sovereign-text-dim truncate">{workspace.path}</p>
        </div>
        <div className="flex gap-1">
          <button
            onClick={handleCreateFile}
            className="p-1.5 hover:bg-sovereign-panel-light rounded transition-colors"
            title="New File"
          >
            <Plus className="w-4 h-4" />
          </button>
          <button
            onClick={handleCreateFolder}
            className="p-1.5 hover:bg-sovereign-panel-light rounded transition-colors"
            title="New Folder"
          >
            <FolderPlus className="w-4 h-4" />
          </button>
          <button
            onClick={handleRefresh}
            className="p-1.5 hover:bg-sovereign-panel-light rounded transition-colors"
            title="Refresh"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* File Tree */}
      <div className="flex-1 overflow-y-auto p-2">
        {fileTree.map(node => (
          <FileTreeNode
            key={node.path}
            node={node}
            level={0}
            expandedFolders={expandedFolders}
            onToggle={toggleFolder}
            onClick={handleFileClick}
          />
        ))}
      </div>
    </div>
  );
}

interface FileTreeNodeProps {
  node: FileNode;
  level: number;
  expandedFolders: Set<string>;
  onToggle: (path: string) => void;
  onClick: (node: FileNode) => void;
}

function FileTreeNode({ node, level, expandedFolders, onToggle, onClick }: FileTreeNodeProps) {
  const isExpanded = expandedFolders.has(node.path);
  const isFolder = node.type === 'directory';

  return (
    <div>
      <div
        className="flex items-center gap-1 px-2 py-1 hover:bg-sovereign-panel-light rounded cursor-pointer transition-colors"
        style={{ paddingLeft: `${level * 16 + 8}px` }}
        onClick={() => onClick(node)}
      >
        {/* Expand/Collapse Icon */}
        {isFolder && (
          <span className="w-4 h-4 flex items-center justify-center">
            {isExpanded ? (
              <ChevronDown className="w-3 h-3" />
            ) : (
              <ChevronRight className="w-3 h-3" />
            )}
          </span>
        )}
        {!isFolder && <span className="w-4" />}

        {/* Folder/File Icon */}
        {isFolder ? (
          isExpanded ? (
            <FolderOpen className="w-4 h-4 text-sovereign-cyan" />
          ) : (
            <Folder className="w-4 h-4 text-sovereign-cyan" />
          )
        ) : (
          <File className="w-4 h-4 text-sovereign-text-dim" />
        )}

        {/* Name */}
        <span className="text-sm flex-1">{node.name}</span>

        {/* Git Status */}
        {node.gitStatus && (
          <span className={`text-xs font-medium ${getGitStatusColor(node.gitStatus)}`}>
            {node.gitStatus}
          </span>
        )}
      </div>

      {/* Children */}
      {isFolder && isExpanded && node.children && (
        <div>
          {node.children.map(child => (
            <FileTreeNode
              key={child.path}
              node={child}
              level={level + 1}
              expandedFolders={expandedFolders}
              onToggle={onToggle}
              onClick={onClick}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function getGitStatusColor(status: string): string {
  switch (status) {
    case 'M':
      return 'text-yellow-500';
    case 'A':
      return 'text-green-500';
    case 'D':
      return 'text-red-500';
    case 'U':
      return 'text-purple-500';
    case '?':
      return 'text-gray-500';
    default:
      return 'text-sovereign-text-dim';
  }
}
