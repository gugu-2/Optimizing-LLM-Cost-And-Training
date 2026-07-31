"use client";

import { useState } from "react";
import { Beaker, GitBranch, ShieldCheck, CheckCircle2, RefreshCw } from "lucide-react";

export default function ExperimentsPage() {
  const [canaryConfig, setCanaryConfig] = useState({
    model: "gemini-2.5-pro",
    trafficPct: 15.0,
    rollbackThreshold: 15.0,
  });

  const variants = [
    {
      id: "control",
      name: "Control (Baseline System Prompt)",
      prompt: "You are a helpful AI assistant.",
      traffic: "50%",
      winRate: "52.4%",
      status: "Active",
    },
    {
      id: "variant_a",
      name: "Variant A (Concise Expert)",
      prompt: "You are a concise domain expert. Respond in bullet points.",
      traffic: "25%",
      winRate: "68.9%",
      status: "Promoted Winner",
    },
    {
      id: "variant_b",
      name: "Variant B (Friendly Guide)",
      prompt: "You are a warm, professional assistant. Always ask a follow-up.",
      traffic: "25%",
      winRate: "44.1%",
      status: "Active",
    },
  ];

  return (
    <div className="flex flex-col space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight flex items-center space-x-3">
          <Beaker className="text-[#494fdf]" size={32} />
          <span>A/B Testing & LLM Canary Deployments</span>
        </h1>
        <p className="text-sm theme-text-muted mt-1">
          Optimizely for AI prompts: test system prompt variants and shadow candidate models with automated LLM-as-a-Judge rollbacks.
        </p>
      </div>

      {/* Canary Deployment Section */}
      <div className="p-6 rounded-2xl theme-card shadow-sm flex flex-col space-y-6">
        <div className="flex items-center justify-between border-b border-[var(--border-color)] pb-4">
          <div>
            <h2 className="text-lg font-bold flex items-center space-x-2">
              <GitBranch size={20} className="text-[#00a87e]" />
              <span>LLM Canary Shadow Router</span>
            </h2>
            <p className="text-xs theme-text-muted mt-1">
              Shadows a percentage of live traffic to candidate models and triggers auto-rollback if quality drops.
            </p>
          </div>
          <span className="px-3 py-1 rounded-full bg-[rgba(0,168,126,0.15)] text-[#00a87e] text-xs font-bold border border-[#00a87e]/30 flex items-center space-x-1">
            <CheckCircle2 size={14} />
            <span>Shadow Active</span>
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          <div className="flex flex-col space-y-2">
            <label className="text-xs font-bold theme-text-muted uppercase">Candidate Model</label>
            <input
              type="text"
              value={canaryConfig.model}
              onChange={(e) => setCanaryConfig({ ...canaryConfig, model: e.target.value })}
              className="px-4 py-2.5 rounded-xl border border-[var(--border-color)] bg-[var(--bg-canvas)] text-sm font-semibold focus:outline-none focus:border-[#494fdf]"
            />
          </div>

          <div className="flex flex-col space-y-2">
            <label className="text-xs font-bold theme-text-muted uppercase">Shadow Traffic Split</label>
            <input
              type="number"
              value={canaryConfig.trafficPct}
              onChange={(e) => setCanaryConfig({ ...canaryConfig, trafficPct: parseFloat(e.target.value) })}
              className="px-4 py-2.5 rounded-xl border border-[var(--border-color)] bg-[var(--bg-canvas)] text-sm font-semibold focus:outline-none focus:border-[#494fdf]"
            />
          </div>

          <div className="flex flex-col space-y-2">
            <label className="text-xs font-bold theme-text-muted uppercase">Auto-Rollback Quality Loss Threshold</label>
            <input
              type="number"
              value={canaryConfig.rollbackThreshold}
              onChange={(e) => setCanaryConfig({ ...canaryConfig, rollbackThreshold: parseFloat(e.target.value) })}
              className="px-4 py-2.5 rounded-xl border border-[var(--border-color)] bg-[var(--bg-canvas)] text-sm font-semibold focus:outline-none focus:border-[#494fdf]"
            />
          </div>
        </div>
      </div>

      {/* System Prompt A/B Test Variants */}
      <div className="flex flex-col space-y-4">
        <h2 className="text-lg font-bold">Active System Prompt Variants</h2>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {variants.map((v) => (
            <div key={v.id} className="p-6 rounded-2xl theme-card flex flex-col justify-between space-y-4 shadow-sm border border-[var(--border-color)]">
              <div>
                <div className="flex items-center justify-between">
                  <span className="text-xs font-extrabold uppercase theme-text-muted">{v.id}</span>
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                    v.status === "Promoted Winner" ? "bg-[#00a87e]/20 text-[#00a87e]" : "bg-slate-700/30 text-slate-300"
                  }`}>
                    {v.status}
                  </span>
                </div>
                <h3 className="text-base font-bold mt-2">{v.name}</h3>
                <p className="text-xs font-mono theme-text-muted mt-2 bg-[var(--bg-canvas)] p-3 rounded-xl border border-[var(--border-color)]">
                  "{v.prompt}"
                </p>
              </div>

              <div className="pt-2 border-t border-[var(--border-color)] flex items-center justify-between">
                <div>
                  <span className="text-[10px] theme-text-muted uppercase block">Traffic Split</span>
                  <span className="text-sm font-black">{v.traffic}</span>
                </div>
                <div className="text-right">
                  <span className="text-[10px] theme-text-muted uppercase block">User Win Rate</span>
                  <span className="text-sm font-black text-[#00a87e]">{v.winRate}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
