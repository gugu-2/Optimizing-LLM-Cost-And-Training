"use client";

import { useState } from "react";
import { DollarSign, ShieldAlert, Zap, TrendingDown, Layers } from "lucide-react";

export default function BillingPage() {
  const [budget, setBudget] = useState({
    dailyUsd: 10.0,
    hourlyUsd: 2.0,
    perRequestUsd: 0.05,
    onExceeded: "downgrade",
  });

  const [spend, setSpend] = useState({
    todaySpendUsd: 3.42,
    monthlySpendUsd: 84.50,
    projectedMonthlyUsd: 105.00,
    arbitrageSavedUsd: 412.30,
  });

  const providers = [
    { name: "Google Gemini 2.5 Flash", costPer1M: "$0.075", status: "Selected (Cheapest Provider)", savings: "82% vs GPT-4o" },
    { name: "OpenAI GPT-4o-mini", costPer1M: "$0.150", status: "Fallback Provider", savings: "50% vs GPT-4o" },
    { name: "Anthropic Claude 3.5 Haiku", costPer1M: "$0.250", status: "Available", savings: "25% vs GPT-4o" },
    { name: "OpenAI GPT-4o (Direct)", costPer1M: "$2.500", status: "High-Cost Baseline", savings: "Baseline" },
  ];

  return (
    <div className="flex flex-col space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight flex items-center space-x-3">
          <DollarSign className="text-[#00a87e]" size={32} />
          <span>Cost Control & Budget Oracle</span>
        </h1>
        <p className="text-sm theme-text-muted mt-1">
          Hard gateway budget enforcement preventing runaway LLM invoices and real-time spot-price provider arbitrage.
        </p>
      </div>

      {/* Spend KPIs */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-5">
        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase">
            <span>Today's Spend</span>
            <DollarSign size={18} className="text-[#00a87e]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black text-[#00a87e]">${spend.todaySpendUsd.toFixed(2)}</span>
            <div className="w-full bg-[rgba(255,255,255,0.1)] rounded-full h-2 mt-3 overflow-hidden">
              <div
                className="bg-[#00a87e] h-2 rounded-full"
                style={{ width: `${(spend.todaySpendUsd / budget.dailyUsd) * 100}%` }}
              ></div>
            </div>
            <span className="text-[10px] theme-text-muted mt-1 block">
              {((spend.todaySpendUsd / budget.dailyUsd) * 100).toFixed(1)}% of ${budget.dailyUsd.toFixed(2)} daily limit
            </span>
          </div>
        </div>

        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase">
            <span>Monthly Total</span>
            <Layers size={18} className="text-[#494fdf]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black">${spend.monthlySpendUsd.toFixed(2)}</span>
            <span className="text-xs theme-text-muted block mt-1">Projected: ${spend.projectedMonthlyUsd.toFixed(2)}</span>
          </div>
        </div>

        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase">
            <span>Arbitrage Saved</span>
            <TrendingDown size={18} className="text-[#00a87e]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black text-[#00a87e]">${spend.arbitrageSavedUsd.toFixed(2)}</span>
            <span className="text-xs theme-text-muted block mt-1">Provider routing savings</span>
          </div>
        </div>

        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase">
            <span>Oracle Status</span>
            <Zap size={18} className="text-[#00a87e]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black text-[#00a87e]">Enforcing</span>
            <span className="text-xs theme-text-muted block mt-1">Pre-flight cost evaluation active</span>
          </div>
        </div>
      </div>

      {/* Budget Oracle Configuration & Arbitrage Matrix */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Budget Oracle Config */}
        <div className="p-6 rounded-2xl theme-card flex flex-col space-y-5 shadow-sm">
          <div>
            <h2 className="text-lg font-bold flex items-center space-x-2">
              <ShieldAlert size={20} className="text-[#494fdf]" />
              <span>Budget Oracle Controls</span>
            </h2>
            <p className="text-xs theme-text-muted mt-1">
              Set hard spending caps per tenant. Cerberus intercepts calls before hit upstream APIs.
            </p>
          </div>

          <div className="flex flex-col space-y-4">
            <div className="flex flex-col space-y-1.5">
              <label className="text-xs font-bold theme-text-muted uppercase">Daily Budget Limit (USD)</label>
              <input
                type="number"
                step="0.50"
                value={budget.dailyUsd}
                onChange={(e) => setBudget({ ...budget, dailyUsd: parseFloat(e.target.value) })}
                className="px-4 py-2.5 rounded-xl border border-[var(--border-color)] bg-[var(--bg-canvas)] text-sm font-semibold focus:outline-none focus:border-[#494fdf]"
              />
            </div>

            <div className="flex flex-col space-y-1.5">
              <label className="text-xs font-bold theme-text-muted uppercase">Action on Budget Exceeded</label>
              <select
                value={budget.onExceeded}
                onChange={(e) => setBudget({ ...budget, onExceeded: e.target.value })}
                className="px-4 py-2.5 rounded-xl border border-[var(--border-color)] bg-[var(--bg-canvas)] text-sm font-semibold focus:outline-none focus:border-[#494fdf]"
              >
                <option value="downgrade">Auto-Downgrade Model (Flash Model)</option>
                <option value="cache_only">Cache-Only Mode (Serve from TurboVec only)</option>
                <option value="reject">Hard Reject (HTTP 429 Limit Exceeded)</option>
              </select>
            </div>
          </div>
        </div>

        {/* Real-Time Spot-Price Arbitrage Matrix */}
        <div className="p-6 rounded-2xl theme-card flex flex-col space-y-5 shadow-sm">
          <div>
            <h2 className="text-lg font-bold flex items-center space-x-2">
              <Zap size={20} className="text-[#00a87e]" />
              <span>Real-Time Provider Arbitrage</span>
            </h2>
            <p className="text-xs theme-text-muted mt-1">
              Cerberus dynamically routes requests to the lowest-cost cloud provider matching prompt intent.
            </p>
          </div>

          <div className="flex flex-col space-y-3">
            {providers.map((p, idx) => (
              <div key={idx} className="p-3 rounded-xl border border-[var(--border-color)] flex items-center justify-between">
                <div>
                  <span className="text-xs font-bold block">{p.name}</span>
                  <span className="text-[10px] theme-text-muted">{p.status}</span>
                </div>
                <div className="text-right">
                  <span className="text-xs font-black text-[#00a87e] block">{p.costPer1M}</span>
                  <span className="text-[10px] text-[#00a87e] font-semibold">{p.savings}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
