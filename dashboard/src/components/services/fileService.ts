// Service for file system operations via code-server or Kernel

import type { FileNode } from '../types';

const KERNEL_BASE_URL = 'http://localhost:8888';

export class FileService {
  private static instance: FileService;

  private constructor() {}

  static getInstance(): FileService {
    if (!FileService.instance) {
      FileService.instance = new FileService();
    }
    return FileService.instance;
  }

  /**
   * Open folder dialog (native OS dialog)
   */
  async openFolder(): Promise<string | null> {
    try {
      // For web-based IDE, we'll use a simple input for now
      // In Electron, this would use dialog.showOpenDialog
      const path = prompt('Enter workspace path (e.g., C:\\\\projects\\\\my-app):');
      return path;
    } catch (error) {
      console.error('Open folder error:', error);
      return null;
    }
  }

  /**
   * Read directory contents
   */
  async readDirectory(path: string): Promise<FileNode[]> {
    try {
      // TODO: Call code-server API or kernel API
      // For now, return mock data
      return this.getMockFileTree(path);
    } catch (error) {
      console.error('Read directory error:', error);
      return [];
    }
  }

  /**
   * Read file content
   */
  async readFile(filepath: string): Promise<string> {
    try {
      // TODO: Call code-server API or kernel API
      // For now, return mock content
      return this.getMockFileContent(filepath);
    } catch (error) {
      console.error('Read file error:', error);
      return '';
    }
  }

  /**
   * Write file content
   */
  async writeFile(filepath: string, content: string): Promise<boolean> {
    try {
      // TODO: Call code-server API or kernel API
      console.log(`Writing file: ${filepath}`);
      return true;
    } catch (error) {
      console.error('Write file error:', error);
      return false;
    }
  }

  /**
   * Create new file
   */
  async createFile(dirPath: string, filename: string): Promise<boolean> {
    try {
      const filepath = `${dirPath}/${filename}`;
      return this.writeFile(filepath, '');
    } catch (error) {
      console.error('Create file error:', error);
      return false;
    }
  }

  /**
   * Create new folder
   */
  async createFolder(dirPath: string, foldername: string): Promise<boolean> {
    try {
      // TODO: Call code-server API or kernel API
      console.log(`Creating folder: ${dirPath}/${foldername}`);
      return true;
    } catch (error) {
      console.error('Create folder error:', error);
      return false;
    }
  }

  /**
   * Delete file or folder
   */
  async delete(path: string): Promise<boolean> {
    try {
      // TODO: Call code-server API or kernel API
      console.log(`Deleting: ${path}`);
      return true;
    } catch (error) {
      console.error('Delete error:', error);
      return false;
    }
  }

  /**
   * Rename file or folder
   */
  async rename(oldPath: string, newPath: string): Promise<boolean> {
    try {
      // TODO: Call code-server API or kernel API
      console.log(`Renaming: ${oldPath} -> ${newPath}`);
      return true;
    } catch (error) {
      console.error('Rename error:', error);
      return false;
    }
  }

  // Mock data for development
  private getMockFileTree(basePath: string): FileNode[] {
    return [
      {
        name: 'src',
        path: `${basePath}/src`,
        type: 'directory',
        children: [
          {
            name: 'App.tsx',
            path: `${basePath}/src/App.tsx`,
            type: 'file',
            gitStatus: 'M',
          },
          {
            name: 'main.tsx',
            path: `${basePath}/src/main.tsx`,
            type: 'file',
          },
          {
            name: 'components',
            path: `${basePath}/src/components`,
            type: 'directory',
            children: [
              {
                name: 'Button.tsx',
                path: `${basePath}/src/components/Button.tsx`,
                type: 'file',
              },
            ],
          },
        ],
      },
      {
        name: 'public',
        path: `${basePath}/public`,
        type: 'directory',
        children: [
          {
            name: 'index.html',
            path: `${basePath}/public/index.html`,
            type: 'file',
          },
        ],
      },
      {
        name: 'package.json',
        path: `${basePath}/package.json`,
        type: 'file',
      },
      {
        name: 'README.md',
        path: `${basePath}/README.md`,
        type: 'file',
        gitStatus: 'A',
      },
    ];
  }

  private getMockFileContent(filepath: string): string {
    const filename = filepath.split('/').pop() || '';
    
    if (filename.endsWith('.tsx') || filename.endsWith('.jsx')) {
      return `import React from 'react';

export default function ${filename.split('.')[0]}() {
  return (
    <div className="container">
      <h1>Hello from ${filename}</h1>
    </div>
  );
}
`;
    }
    
    if (filename === 'package.json') {
      return `{
  "name": "my-app",
  "version": "1.0.0",
  "dependencies": {
    "react": "^18.2.0"
  }
}
`;
    }
    
    if (filename === 'README.md') {
      return `# My Project

This is a sample project.
`;
    }
    
    return `// File: ${filename}\n\n// Add your code here\n`;
  }
}

export const fileService = FileService.getInstance();
