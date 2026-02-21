import React, { useState } from 'react';
import { Shield, Key, Save, Eye, EyeOff, AlertCircle } from 'lucide-react';
import { Card, Badge } from './UIComponents';

const API_BASE = `${window.location.origin}/api`;

export const SecretVault = () => {
    const [secrets, setSecrets] = useState({
        OPENROUTER_API_KEY: "",
        GEMINI_API_KEY: "",
        ANTHROPIC_API_KEY: ""
    });
    const [visible, setVisible] = useState({});
    const [isSaving, setIsSaving] = useState(false);

    const handleUpdate = (key, value) => {
        setSecrets(prev => ({ ...prev, [key]: value }));
    };

    const toggleVisibility = (key) => {
        setVisible(prev => ({ ...prev, [key]: !prev[key] }));
    };

    const handleSave = async (key) => {
        if (!secrets[key]) return;
        setIsSaving(true);
        try {
            const res = await fetch(`${API_BASE}/config/env`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ [key]: secrets[key] })
            });
            const data = await res.json();
            if (data.status === "success") {
                alert(`${key} Updated & Hot-Reloaded`);
                setSecrets(prev => ({ ...prev, [key]: "" }));
            }
        } catch (err) {
            alert("Failed to update secret");
        } finally {
            setIsSaving(false);
        }
    };

    const KeyInput = ({ id, label }) => (
        <div className="glass-panel !p-6 bg-white/5 border-white/5 space-y-4">
            <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                    <Key className="w-4 h-4 text-color-secondary" />
                    <span className="text-[10px] uppercase font-bold tracking-widest">{label}</span>
                </div>
                <button onClick={() => toggleVisibility(id)} className="opacity-40 hover:opacity-100">
                    {visible[id] ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
            </div>
            <div className="flex gap-2">
                <input
                    type={visible[id] ? "text" : "password"}
                    value={secrets[id]}
                    onChange={(e) => handleUpdate(id, e.target.value)}
                    placeholder="sk-or-v1-..."
                    className="flex-1 bg-black/40 border border-white/10 rounded p-2 text-xs font-mono outline-none focus:border-color-primary"
                />
                <button
                    onClick={() => handleSave(id)}
                    disabled={isSaving || !secrets[id]}
                    className="nav-item !bg-color-secondary !text-black !p-2 disabled:opacity-30"
                >
                    <Save className="w-4 h-4" />
                </button>
            </div>
        </div>
    );

    return (
        <div className="space-y-8 max-w-2xl">
            <div className="flex items-center gap-3">
                <Shield className="w-6 h-6 text-color-secondary" />
                <div>
                    <h2 className="text-xl font-bold uppercase tracking-widest">Secret Vault</h2>
                    <p className="text-xs text-text-dim">Secure environment configuration and API management</p>
                </div>
            </div>

            <div className="bg-color-warning/10 border border-color-warning/20 p-4 rounded flex items-start gap-3">
                <AlertCircle className="w-5 h-5 text-color-warning mt-0.5" />
                <div className="text-xs text-color-warning leading-relaxed">
                    <span className="font-bold">CAUTION:</span> Updating keys here will modify your <code>.env</code> file. The Kernel will attempt a hot-reload without restarting.
                </div>
            </div>

            <div className="space-y-4">
                <KeyInput id="OPENROUTER_API_KEY" label="OpenRouter API Key" />
                <KeyInput id="GEMINI_API_KEY" label="Gemini (Google) API Key" />
                <KeyInput id="ANTHROPIC_API_KEY" label="Anthropic API Key" />
            </div>
        </div>
    );
};
