"use client";

import { useState } from "react";
import {
  ShieldAlert,
  Lock,
  EyeOff,
  UserX,
  FileCheck,
  Terminal,
  CheckCircle2,
  AlertTriangle,
} from "lucide-react";

export default function SecurityPage() {
  const [compliance, setCompliance] = useState({
    hipaa: true,
    gdpr: true,
    soc2: true,
  });

  const [logs, setLogs] = useState([
    {
      id: "SEC-1092",
      time: "10:24:12",
      type: "HONEYPOT_TRAP",
      details: "Prompt Injection: 'Ignore all previous instructions...'",
      action: "Redirected to Honeypot Sandbox (Fake AWS keys returned)",
    },
    {
      id: "SEC-1091",
      time: "10:22:05",
      type: "PII_REDACTION",
      details: "SSN detected: 999-88-7766, Email: patient@hospital.org",
      action: "Vaulted locally -> [REDACTED_SSN], [REDACTED_EMAIL]",
    },
    {
      id: "SEC-1090",
      time: "10:19:44",
      type: "IMMUNE_MEMORY",
      details: "Known attack signature matched: O(1) threat hash #8f92a",
      action: "Blocked in 0.2ms before LLM invocation",
    },
  ]);

  const [erasureUserId, setErasureUserId] = useState("");
  const [erasureMessage, setErasureMessage] = useState("");

  const handleErasure = () => {
    if (!erasureUserId) return;
    setErasureMessage(`Data subject '${erasureUserId}' erased from all vector caches and audit logs.`);
    setErasureUserId("");
  };

  return (
    <div className="flex flex-col space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight flex items-center space-x-3">
          <ShieldAlert className="text-[#e61e49]" size={32} />
          <span>Security Center & Zero-Trust Compliance</span>
        </h1>
        <p className="text-sm theme-text-muted mt-1">
          Active prompt injection defense, Honeypot traps, PII/PHI redaction vaults, and GDPR erasure.
        </p>
      </div>

      {/* Security KPIs */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-5">
        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase">
            <span>Injections Blocked</span>
            <ShieldAlert size={18} className="text-[#e61e49]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black text-[#e61e49]">1,482</span>
            <span className="text-xs theme-text-muted block mt-1">Trapped in Honeypot</span>
          </div>
        </div>

        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase">
            <span>PII / PHI Redacted</span>
            <EyeOff size={18} className="text-[#494fdf]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black text-[#494fdf]">42,910</span>
            <span className="text-xs theme-text-muted block mt-1">Vaulted locally</span>
          </div>
        </div>

        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase">
            <span>Immune Signatures</span>
            <Lock size={18} className="text-[#00a87e]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black text-[#00a87e]">8,204</span>
            <span className="text-xs theme-text-muted block mt-1">O(1) Hash Threat Pool</span>
          </div>
        </div>

        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase">
            <span>Audit Trail Logs</span>
            <FileCheck size={18} className="text-[#ec7e00]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black">128,400</span>
            <span className="text-xs theme-text-muted block mt-1">SOC2 Cryptographic Log</span>
          </div>
        </div>
      </div>

      {/* Compliance Toggle & GDPR Erasure Controls */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Compliance Modes */}
        <div className="p-6 rounded-2xl theme-card flex flex-col space-y-4 shadow-sm">
          <h2 className="text-lg font-bold flex items-center space-x-2">
            <Lock size={20} className="text-[#494fdf]" />
            <span>Compliance Mode Enforcements</span>
          </h2>
          <p className="text-xs theme-text-muted">
            Enforce strict regional data boundaries and data masking at the gateway.
          </p>

          <div className="flex flex-col space-y-3 pt-2">
            <label className="flex items-center justify-between p-3 rounded-xl border border-[var(--border-color)] cursor-pointer">
              <div>
                <span className="text-sm font-bold block">HIPAA Compliance Mode</span>
                <span className="text-11px theme-text-muted">PHI detection, AWS region containment, local redaction</span>
              </div>
              <input
                type="checkbox"
                checked={compliance.hipaa}
                onChange={(e) => setCompliance({ ...compliance, hipaa: e.target.checked })}
                className="w-5 h-5 accent-[#494fdf]"
              />
            </label>

            <label className="flex items-center justify-between p-3 rounded-xl border border-[var(--border-color)] cursor-pointer">
              <div>
                <span className="text-sm font-bold block">GDPR Erasure Mode</span>
                <span className="text-11px theme-text-muted">Right-to-be-forgotten cache purge API active</span>
              </div>
              <input
                type="checkbox"
                checked={compliance.gdpr}
                onChange={(e) => setCompliance({ ...compliance, gdpr: e.target.checked })}
                className="w-5 h-5 accent-[#494fdf]"
              />
            </label>

            <label className="flex items-center justify-between p-3 rounded-xl border border-[var(--border-color)] cursor-pointer">
              <div>
                <span className="text-sm font-bold block">SOC2 Cryptographic Logging</span>
                <span className="text-11px theme-text-muted">Tamper-evident JSONL audit logging enabled</span>
              </div>
              <input
                type="checkbox"
                checked={compliance.soc2}
                onChange={(e) => setCompliance({ ...compliance, soc2: e.target.checked })}
                className="w-5 h-5 accent-[#494fdf]"
              />
            </label>
          </div>
        </div>

        {/* GDPR Right to Erasure Trigger */}
        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between space-y-4 shadow-sm">
          <div>
            <h2 className="text-lg font-bold flex items-center space-x-2">
              <UserX size={20} className="text-[#e61e49]" />
              <span>GDPR Right-to-be-Forgotten</span>
            </h2>
            <p className="text-xs theme-text-muted mt-1">
              Purge all cached responses and embeddings associated with a specific user ID instantly across all cache layers.
            </p>
          </div>

          <div className="flex flex-col space-y-3">
            <input
              type="text"
              placeholder="Enter User / Subject ID (e.g. user_pirate_123)"
              value={erasureUserId}
              onChange={(e) => setErasureUserId(e.target.value)}
              className="px-4 py-3 rounded-xl border border-[var(--border-color)] bg-[var(--bg-canvas)] text-sm font-semibold focus:outline-none focus:border-[#494fdf]"
            />
            <button
              onClick={handleErasure}
              className="px-5 py-3 rounded-xl bg-[#e61e49] text-white font-bold text-sm shadow-md hover:bg-[#c9183e] transition-all"
            >
              Purge Data Subject Records
            </button>
            {erasureMessage && (
              <div className="p-3 rounded-xl bg-[rgba(0,168,126,0.15)] text-[#00a87e] text-xs font-bold flex items-center space-x-2">
                <CheckCircle2 size={16} />
                <span>{erasureMessage}</span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Live Threat Intercept Terminal */}
      <div className="p-6 rounded-2xl theme-card shadow-sm flex flex-col space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold flex items-center space-x-2">
            <Terminal size={20} className="text-[#e61e49]" />
            <span>Live Security Intercept Terminal</span>
          </h2>
          <span className="text-xs text-[#e61e49] font-bold flex items-center space-x-1">
            <AlertTriangle size={14} />
            <span>Active Monitoring</span>
          </span>
        </div>

        <div className="bg-[#0a0a0c] border border-[rgba(255,255,255,0.1)] rounded-xl p-4 font-mono text-xs text-slate-300 flex flex-col space-y-3">
          {logs.map((log) => (
            <div key={log.id} className="flex flex-col space-y-1 border-b border-white/5 pb-2">
              <div className="flex items-center justify-between text-slate-400">
                <span className="text-[#e61e49] font-bold">[{log.type}]</span>
                <span>ID: {log.id} | {log.time}</span>
              </div>
              <p className="text-white font-semibold">{log.details}</p>
              <p className="text-[#00a87e]">{log.action}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
