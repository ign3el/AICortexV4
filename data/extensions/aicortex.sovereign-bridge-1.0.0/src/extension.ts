import * as vscode from 'vscode';
import express = require('express');
import cors = require('cors');
import bodyParser = require('body-parser');
import * as path from 'path';
import * as fs from 'fs';

const PORT = 9090;
const app = express();

app.use(cors());
app.use(bodyParser.json());

// --- FS Helper ---
function getPath(uri: string): vscode.Uri {
    // Basic validatons can go here
    return vscode.Uri.file(uri);
}

// --- Routes ---

// Health Check
app.get('/api/health', (req, res) => {
    res.json({ status: 'active', mode: 'sovereign-bridge', workspace: vscode.workspace.name });
});

// FS: List Directory
app.post('/api/fs/readdir', async (req, res) => {
    try {
        const { path: dirPath } = req.body;
        if (!dirPath) {
            // If no path, default to first workspace folder
            const wsFolder = vscode.workspace.workspaceFolders?.[0];
            if (!wsFolder) {
                return res.status(400).json({ error: 'No workspace open' });
            }
            // For simplicity in this demo, just list that root
            // In reality, we want to handle absolute paths
            const files = await vscode.workspace.fs.readDirectory(wsFolder.uri);
            return res.json(files.map(([name, type]) => ({ name, type, path: path.join(wsFolder.uri.fsPath, name) })));
        }

        const uri = vscode.Uri.file(dirPath);
        const files = await vscode.workspace.fs.readDirectory(uri);
        // Map VS Code FileType to string/number if needed, or send raw
        // 1=File, 2=Directory, 64=Symlink
        res.json(files.map(([name, type]) => ({ name, type })));
    } catch (error: any) {
        res.status(500).json({ error: error.message });
    }
});

// FS: Read File
app.post('/api/fs/read', async (req, res) => {
    try {
        const { path: filePath } = req.body;
        const uri = vscode.Uri.file(filePath);
        const content = await vscode.workspace.fs.readFile(uri);
        // Return as info or text? usually text for IDE
        res.send(Buffer.from(content));
    } catch (error: any) {
        res.status(500).json({ error: error.message });
    }
});

// FS: Write File
app.post('/api/fs/write', async (req, res) => {
    try {
        const { path: filePath, content } = req.body;
        const uri = vscode.Uri.file(filePath);
        const data = Buffer.from(content); // Content can be string or bytes
        await vscode.workspace.fs.writeFile(uri, new Uint8Array(data));
        res.json({ success: true });
    } catch (error: any) {
        res.status(500).json({ error: error.message });
    }
});

// Terminal: Create
app.post('/api/term/create', async (req, res) => {
    try {
        // We can't easily stream terminal IO via REST need WebSocket
        // But we can spawn a terminal
        const term = vscode.window.createTerminal("Sovereign Term");
        term.show();
        res.json({ success: true, name: term.name });
    } catch (error: any) {
        res.status(500).json({ error: error.message });
    }
});

export function activate(context: vscode.ExtensionContext) {
    const fs = require('fs');
    const logPath = 'C:\\AICortexV4\\bridge_debug_activation.txt';

    // Helper to log to file
    const log = (msg: string) => {
        try {
            const timestamp = new Date().toISOString();
            fs.appendFileSync(logPath, `[${timestamp}] ${msg}\n`);
            console.log(msg);
        } catch (e) {
            console.error('Failed to write log', e);
        }
    };

    log('ACTIVATION STARTED');

    try {
        // Explicitly bind to 127.0.0.1 to avoid IPv6 ambiguity
        const server = app.listen(PORT, '127.0.0.1', () => {
            log(`SUCCESS: Server listening on 127.0.0.1:${PORT}`);
            vscode.window.showInformationMessage(`Sovereign Bridge active on port ${PORT}`);
        });

        server.on('error', (err: any) => {
            log(`ERROR: Server failed to start: ${err.message}`);
            if (err.code === 'EADDRINUSE') {
                log(`CRITICAL: Port ${PORT} is already in use!`);
            }
        });

        context.subscriptions.push({ dispose: () => server.close() });

    } catch (e: any) {
        log(`EXCEPTION: Sync error during startup: ${e.message}`);
    }
}

export function deactivate() { }
