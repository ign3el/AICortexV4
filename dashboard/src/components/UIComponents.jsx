import React, { useState, useEffect } from 'react';
import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";
import { createPortal } from 'react-dom';

export const cn = (...inputs) => {
    return twMerge(clsx(inputs));
};

// Card Component (Obsidian Glass)
export const Card = ({ children, className, ...props }) => (
    <div className={cn("glass-panel p-6 flex flex-col gap-4", className)} {...props}>
        {children}
    </div>
);

// Badge Component (Elite Palette)
export const Badge = ({ children, variant = "default" }) => {
    const variants = {
        default: "border-white/10 bg-white/5 text-text-dim",
        primary: "border-color-primary/30 bg-color-primary/10 text-color-primary",
        success: "border-color-success/30 bg-color-success/10 text-color-success",
        danger: "border-color-danger/30 bg-color-danger/10 text-color-danger",
        warning: "border-color-warning/30 bg-color-warning/10 text-color-warning",
        outline: "border-white/20 bg-transparent text-text-main"
    };

    return (
        <span className={cn("inline-flex items-center rounded-full border px-2.5 py-0.5 text-[9px] font-bold uppercase tracking-widest", variants[variant])}>
            {children}
        </span>
    );
};

// ... (other imports)

export const Modal = ({ isOpen, onClose, title, children, className }) => {
    if (!isOpen) return null;

    return createPortal(
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-start justify-center pt-24 p-6 z-[100]" onClick={onClose}>
            <div className={cn("glass-panel w-full max-w-4xl max-h-[90vh] overflow-hidden flex flex-col", className)} onClick={(e) => e.stopPropagation()}>
                <div className="flex justify-between items-center p-6 border-b border-white/5 bg-white/5">
                    <h2 className="text-sm font-bold uppercase tracking-[0.2em]">{title}</h2>
                    <button onClick={onClose} className="text-xl opacity-30 hover:opacity-100 transition-opacity">&times;</button>
                </div>
                <div className="flex-1 overflow-y-auto p-8">
                    {children}
                </div>
            </div>
        </div>,
        document.body
    );
};

// Data Visualizer (Registry Inspection Style)
export const DataVisualizer = ({ data, label, depth = 0 }) => {
    if (data === null || data === undefined) return null;

    const isPrimitive = (val) => ['string', 'number', 'boolean'].includes(typeof val);

    let processedData = data;
    if (typeof data === 'string' && (data.trim().startsWith('{') || data.trim().startsWith('['))) {
        try { processedData = JSON.parse(data); } catch (e) { }
    }

    if (Array.isArray(processedData)) {
        return (
            <div className="space-y-2 mt-2">
                {processedData.map((item, i) => (
                    <div key={i} className="glass-panel !p-2 bg-white/5 text-[10px] font-mono">
                        {isPrimitive(item) ? String(item) : <DataVisualizer data={item} depth={depth + 1} />}
                    </div>
                ))}
            </div>
        );
    }

    if (typeof processedData === 'object' && processedData !== null) {
        return (
            <div className="space-y-1">
                {Object.entries(processedData).map(([key, value]) => (
                    <div key={key} className="grid grid-cols-[120px_1fr] gap-4 border-b border-white/5 py-2 last:border-0 items-start">
                        <div className="text-[9px] uppercase font-bold text-text-dim pt-0.5">{key}</div>
                        <div className="text-[10px] font-mono whitespace-pre-wrap break-all">
                            {isPrimitive(value) ? String(value) : <DataVisualizer data={value} depth={depth + 1} />}
                        </div>
                    </div>
                ))}
            </div>
        );
    }

    return <span className="font-mono">{String(processedData)}</span>;
};


// Premium Combobox (Nebula V2)
export const Combobox = ({ value, onChange, options = [], placeholder = "Select...", className }) => {
    const [isOpen, setIsOpen] = useState(false);
    const [search, setSearch] = useState("");
    const wrapperRef = React.useRef(null);

    React.useEffect(() => {
        const handleClickOutside = (event) => {
            if (wrapperRef.current && !wrapperRef.current.contains(event.target)) {
                setIsOpen(false);
            }
        };
        document.addEventListener("mousedown", handleClickOutside);
        return () => document.removeEventListener("mousedown", handleClickOutside);
    }, []);

    const filteredOptions = options.filter(opt =>
        opt.toLowerCase().includes(search.toLowerCase())
    );

    return (
        <div className="relative" ref={wrapperRef}>
            <div
                className={cn(
                    "w-full bg-black/60 border border-white/10 rounded p-2 text-[10px] text-color-primary font-mono outline-none flex items-center justify-between cursor-pointer hover:border-color-primary/50 transition-colors",
                    className
                )}
                onClick={() => setIsOpen(!isOpen)}
            >
                <span className={!value ? "opacity-50" : ""}>{value || placeholder}</span>
                <div className="opacity-50 text-[8px]">▼</div>
            </div>

            {isOpen && (
                <div className="absolute top-full left-0 w-full mt-1 bg-[#0a0510] border border-white/10 rounded-md shadow-2xl z-50 overflow-hidden animate-entry max-h-48 overflow-y-auto">
                    <input
                        type="text"
                        autoFocus
                        placeholder="Filter..."
                        className="w-full bg-transparent border-b border-white/5 p-2 text-[10px] text-white outline-none"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        onClick={(e) => e.stopPropagation()}
                    />
                    {filteredOptions.length === 0 ? (
                        <div className="p-2 text-[10px] text-text-dim opacity-50 italic">No matches found</div>
                    ) : (
                        filteredOptions.map(opt => (
                            <div
                                key={opt}
                                className={cn(
                                    "p-2 text-[10px] cursor-pointer hover:bg-white/10 transition-colors flex items-center justify-between",
                                    value === opt && "text-color-primary bg-color-primary/10"
                                )}
                                onClick={() => {
                                    onChange(opt);
                                    setIsOpen(false);
                                    setSearch("");
                                }}
                            >
                                {opt}
                                {value === opt && <span className="text-[8px]">●</span>}
                            </div>
                        ))
                    )}
                </div>
            )}
        </div>
    );
};
