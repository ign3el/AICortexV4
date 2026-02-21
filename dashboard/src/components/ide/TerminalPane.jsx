import React, { useEffect, useRef } from 'react';
import { Terminal } from 'xterm';
import { FitAddon } from 'xterm-addon-fit';
import 'xterm/css/xterm.css';
import { useTerminalStore } from '../../lib/ideStore';

export const TerminalPane = () => {
    const terminalRef = useRef(null);
    const xtermInst = useRef(null);
    const fitAddon = useRef(null);
    const { history, addEntry } = useTerminalStore();

    useEffect(() => {
        if (!terminalRef.current) return;

        // Init Terminal
        const term = new Terminal({
            theme: {
                background: '#0a0a0a',
                foreground: '#ffffff',
                cursor: '#00f3ff',
                selectionBackground: '#ffffff33'
            },
            fontFamily: 'JetBrains Mono, Menlo, monospace',
            fontSize: 12,
            cursorBlink: true,
        });

        const fit = new FitAddon();
        term.loadAddon(fit);
        term.open(terminalRef.current);
        fit.fit();

        xtermInst.current = term;
        fitAddon.current = fit;

        // Custom Welcome Message
        term.writeln('\x1b[1;36m SOVEREIGN KERNEL TERMINAL v4.3 \x1b[0m');
        term.writeln(' Type "help" for available commands.');
        term.write('\r\n$ ');

        // Input Handling
        let currentLine = '';
        term.onData(e => {
            switch (e) {
                case '\r': // Enter
                    term.write('\r\n');
                    handleCommand(currentLine.trim(), term);
                    currentLine = '';
                    break;
                case '\u007F': // Backspace
                    if (currentLine.length > 0) {
                        currentLine = currentLine.slice(0, -1);
                        term.write('\b \b');
                    }
                    break;
                default: // Character
                    currentLine += e;
                    term.write(e);
            }
        });

        // Resize Observer
        const resizeObserver = new ResizeObserver(() => {
            fit.fit();
        });
        resizeObserver.observe(terminalRef.current);

        return () => {
            term.dispose();
            resizeObserver.disconnect();
        };
    }, []);

    const handleCommand = (cmd, term) => {
        if (!cmd) {
            term.write('$ ');
            return;
        }

        // Mock Command Execution
        if (cmd === 'clear') {
            term.clear();
        } else if (cmd === 'help') {
            term.writeln(' Available commands: help, clear, status, deploy');
        } else {
            term.writeln(` Command not found: ${cmd}`);
        }

        addEntry(cmd);
        term.write('$ ');
    };

    return (
        <div className="h-full w-full bg-[#0a0a0a] flex flex-col overflow-hidden border-t border-white/10">
            <div className="h-8 bg-[#050505] flex items-center px-4 border-b border-white/5">
                <span className="text-[10px] uppercase font-bold tracking-widest text-white/40">Terminal</span>
                <div className="ml-auto w-2 h-2 rounded-full bg-green-500 animate-pulse" />
            </div>
            <div className="flex-1 p-2 overflow-hidden" ref={terminalRef} />
        </div>
    );
};
