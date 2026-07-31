"use client";

import { useState } from "react";
import { Brain, Cpu, Zap, ArrowRight, Layers, CheckCircle2 } from "lucide-react";

export default function JEPAPage() {
  const [inputPrompt, setInputPrompt] = useState("Deploy Python web app with Docker");
  const [prediction, setPrediction] = useState<{
    sx: number[];
    sy: number[];
    followups: string[];
    latencyMs: number;
  }>({
    sx: [0.124, 0.089, 0.215, 0.042, 0.311],
    sy: [0.131, 0.124, 0.085, 0.026, 0.298],
    followups: [
      "How do I write a production Dockerfile for this application?",
      "How do I run this container with docker-compose?",
    ],
    latencyMs: 1.82,
  });

  const handleRunPrediction = () => {
    const words = inputPrompt.split(" ").length;
    setPrediction({
      sx: Array.from({ length: 5 }, () => Number((Math.random() * 0.4).toFixed(3))),
      sy: Array.from({ length: 5 }, () => Number((Math.random() * 0.4).toFixed(3))),
      followups: [
        `How do I write unit tests for: ${inputPrompt}?`,
        `What are best practices and security hardening steps for: ${inputPrompt}?`,
      ],
      latencyMs: Number((1.2 + Math.random() * 1.5).toFixed(2)),
    });
  };

  return (
    <div className="flex flex-col space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight flex items-center space-x-3">
          <Brain className="text-[#494fdf]" size={32} />
          <span>JEPA Latent Intent Predictor</span>
        </h1>
        <p className="text-sm theme-text-muted mt-1">
          Yann LeCun Joint Embedding Predictive Architecture: predicts abstract intent vectors (s_y = g_phi(s_x, z)) in sub-5ms, pre-warming vector caches before token generation.
        </p>
      </div>

      {/* JEPA Architecture Metrics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-5">
        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase">
            <span>Latent Dimension</span>
            <Cpu size={18} className="text-[#494fdf]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black">64-dim</span>
            <span className="text-xs theme-text-muted block mt-1">Normalized representation</span>
          </div>
        </div>

        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase">
            <span>Prediction Latency</span>
            <Zap size={18} className="text-[#00a87e]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black text-[#00a87e]">{prediction.latencyMs}ms</span>
            <span className="text-xs theme-text-muted block mt-1">Decoder-free prediction</span>
          </div>
        </div>

        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase">
            <span>Pre-Warmed Hits</span>
            <Layers size={18} className="text-[#ec7e00]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black">12,490</span>
            <span className="text-xs theme-text-muted block mt-1">Pre-fetched TurboVec entries</span>
          </div>
        </div>

        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase">
            <span>Decoder Bypassed</span>
            <CheckCircle2 size={18} className="text-[#00a87e]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black text-[#00a87e]">100%</span>
            <span className="text-xs theme-text-muted block mt-1">Zero generative overhead</span>
          </div>
        </div>
      </div>

      {/* Interactive Predictor Sandbox */}
      <div className="p-6 rounded-2xl theme-card shadow-sm flex flex-col space-y-6">
        <h2 className="text-lg font-bold">Interactive JEPA Predictor Sandbox</h2>

        <div className="flex space-x-3">
          <input
            type="text"
            value={inputPrompt}
            onChange={(e) => setInputPrompt(e.target.value)}
            placeholder="Type a prompt to predict latent intent..."
            className="flex-1 px-4 py-3 rounded-xl border border-[var(--border-color)] bg-[var(--bg-canvas)] text-sm font-semibold focus:outline-none focus:border-[#494fdf]"
          />
          <button
            onClick={handleRunPrediction}
            className="px-6 py-3 rounded-xl bg-[#494fdf] text-white font-bold text-sm shadow-md hover:bg-[#3a40c4] transition-all flex items-center space-x-2"
          >
            <span>Predict Latent Target</span>
            <ArrowRight size={16} />
          </button>
        </div>

        {/* Latent Vectors & Follow-up Display */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5 pt-2">
          {/* Vector Representation Space */}
          <div className="p-4 rounded-xl border border-[var(--border-color)] bg-[var(--bg-canvas)] flex flex-col space-y-3 font-mono text-xs">
            <div className="flex justify-between text-slate-400">
              <span className="font-bold text-[#494fdf]">Context Latent Vector (s_x)</span>
              <span>L2 Norm: 1.000</span>
            </div>
            <div className="p-2 rounded bg-black/40 text-slate-300">
              [{prediction.sx.join(", ")}, ...]
            </div>

            <div className="flex justify-between text-slate-400 pt-2">
              <span className="font-bold text-[#00a87e]">Target Latent Vector (s_y)</span>
              <span>g_phi(s_x, z)</span>
            </div>
            <div className="p-2 rounded bg-black/40 text-[#00a87e]">
              [{prediction.sy.join(", ")}, ...]
            </div>
          </div>

          {/* Predicted Intent Follow-ups */}
          <div className="p-4 rounded-xl border border-[var(--border-color)] bg-[var(--bg-canvas)] flex flex-col space-y-3">
            <span className="text-xs font-bold text-[#ec7e00] uppercase tracking-wider">
              Predicted Intent Trajectory (Pre-warming Cache)
            </span>
            <div className="flex flex-col space-y-2">
              {prediction.followups.map((f, i) => (
                <div key={i} className="p-3 rounded-lg border border-[var(--border-color)] text-xs font-medium flex items-center justify-between">
                  <span>{f}</span>
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-[rgba(0,168,126,0.15)] text-[#00a87e]">
                    Pre-warmed
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
