"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.activate = activate;
exports.deactivate = deactivate;
const vscode = require("vscode");
const express = require("express");
const cors = require("cors");
const bodyParser = require("body-parser");
const path = require("path");
const PORT = 9090;
const app = express();
app.use(cors());
app.use(bodyParser.json());
// --- FS Helper ---
function getPath(uri) {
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
    }
    catch (error) {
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
    }
    catch (error) {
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
    }
    catch (error) {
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
    }
    catch (error) {
        res.status(500).json({ error: error.message });
    }
});
function activate(context) {
    console.log('Sovereign Bridge is active!');
    // DEBUG: Write to file to prove we loaded
    try {
        const fs = require('fs');
        fs.writeFileSync('C:\\AICortexV4\\bridge_debug_activation.txt', 'Activation triggered at ' + new Date().toISOString());
    }
    catch (e) {
        console.error("Failed to write debug file", e);
    }
    const server = app.listen(PORT, () => {
        console.log(`Sovereign Bridge Server running on port ${PORT}`);
        vscode.window.showInformationMessage(`Sovereign Bridge active on port ${PORT}`);
    });
    context.subscriptions.push({ dispose: () => server.close() });
}
function deactivate() { }
//# sourceMappingURL=extension.js.map