"use client";

import { useState } from "react";
import { Settings, Server, User, Calendar, Plus, CheckCircle2 } from "lucide-react";

export default function SettingsPage() {
  const [byomModels, setByomModels] = useState([
    { modelName: "llama-3.3-70b-private", endpointUrl: "http://10.0.4.12:8080/v1", status: "Active (Private VPC)" },
    { modelName: "mistral-small-custom", endpointUrl: "http://vllm-node.internal:8000/v1", status: "Active" },
  ]);

  const [newModel, setNewModel] = useState({ modelName: "", endpointUrl: "" });
  const [personaText, setPersonaText] = useState("You are a concise enterprise assistant.");

  const handleRegisterByom = () => {
    if (!newModel.modelName || !newModel.endpointUrl) return;
    setByomModels([...byomModels, { ...newModel, status: "Registered & Verified" }]);
    setNewModel({ modelName: "", endpointUrl: "" });
  };

  return (
    <div className="flex flex-col space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight flex items-center space-x-3">
          <Settings className="text-[#494fdf]" size={32} />
          <span>Gateway Settings & BYOM Registry</span>
        </h1>
        <p className="text-sm theme-text-muted mt-1">
          Register private BYOM (Bring Your Own Model) endpoints, tune persona vectors, and manage fleet warming schedules.
        </p>
      </div>

      {/* BYOM (Bring Your Own Model) Registry */}
      <div className="p-6 rounded-2xl theme-card shadow-sm flex flex-col space-y-5">
        <div className="flex items-center justify-between border-b border-[var(--border-color)] pb-4">
          <div>
            <h2 className="text-lg font-bold flex items-center space-x-2">
              <Server size={20} className="text-[#494fdf]" />
              <span>BYOM Private Model Endpoint Registry</span>
            </h2>
            <p className="text-xs theme-text-muted mt-1">
              Route requests for custom model names directly to your private vLLM, Ollama, or TGI instances inside your VPC.
            </p>
          </div>
        </div>

        {/* Existing BYOM Endpoints */}
        <div className="flex flex-col space-y-3">
          {byomModels.map((m, idx) => (
            <div key={idx} className="p-4 rounded-xl border border-[var(--border-color)] bg-[var(--bg-canvas)] flex items-center justify-between">
              <div>
                <span className="text-sm font-bold block">{m.modelName}</span>
                <span className="text-xs font-mono theme-text-muted">{m.endpointUrl}</span>
              </div>
              <span className="text-xs font-bold px-3 py-1 rounded-full bg-[rgba(0,168,126,0.15)] text-[#00a87e]">
                {m.status}
              </span>
            </div>
          ))}
        </div>

        {/* Register New BYOM Endpoint */}
        <div className="pt-2 flex flex-col space-y-3">
          <span className="text-xs font-bold theme-text-muted uppercase">Register Custom Model Endpoint</span>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <input
              type="text"
              placeholder="Model Name (e.g. llama-3-70b-corp)"
              value={newModel.modelName}
              onChange={(e) => setNewModel({ ...newModel, modelName: e.target.value })}
              className="px-4 py-2.5 rounded-xl border border-[var(--border-color)] bg-[var(--bg-canvas)] text-sm font-semibold focus:outline-none focus:border-[#494fdf]"
            />
            <input
              type="text"
              placeholder="Endpoint URL (e.g. http://10.0.1.5:8000/v1)"
              value={newModel.endpointUrl}
              onChange={(e) => setNewModel({ ...newModel, endpointUrl: e.target.value })}
              className="px-4 py-2.5 rounded-xl border border-[var(--border-color)] bg-[var(--bg-canvas)] text-sm font-semibold focus:outline-none focus:border-[#494fdf]"
            />
            <button
              onClick={handleRegisterByom}
              className="px-5 py-2.5 rounded-xl bg-[#494fdf] text-white font-bold text-sm shadow-md hover:bg-[#3a40c4] transition-all flex items-center justify-center space-x-2"
            >
              <Plus size={16} />
              <span>Register BYOM Endpoint</span>
            </button>
          </div>
        </div>
      </div>

      {/* Semantic Persona Engine & Fleet Warming Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Semantic Persona Engine */}
        <div className="p-6 rounded-2xl theme-card flex flex-col space-y-4 shadow-sm">
          <div>
            <h2 className="text-lg font-bold flex items-center space-x-2">
              <User size={20} className="text-[#00a87e]" />
              <span>Semantic Persona Engine</span>
            </h2>
            <p className="text-xs theme-text-muted mt-1">
              Tune tenant brand voice dynamically without expensive fine-tuning costs.
            </p>
          </div>

          <div className="flex flex-col space-y-3">
            <label className="text-xs font-bold theme-text-muted uppercase">Brand Voice System Prompt Vector</label>
            <textarea
              rows={3}
              value={personaText}
              onChange={(e) => setPersonaText(e.target.value)}
              className="px-4 py-3 rounded-xl border border-[var(--border-color)] bg-[var(--bg-canvas)] text-xs font-mono focus:outline-none focus:border-[#494fdf]"
            />
            <button className="px-4 py-2.5 rounded-xl bg-[#00a87e] text-white font-bold text-xs shadow-md hover:bg-[#008f6b] transition-all self-start">
              Update Persona Vector
            </button>
          </div>
        </div>

        {/* Fleet Warming Scheduler */}
        <div className="p-6 rounded-2xl theme-card flex flex-col space-y-4 shadow-sm">
          <div>
            <h2 className="text-lg font-bold flex items-center space-x-2">
              <Calendar size={20} className="text-[#ec7e00]" />
              <span>Predictive Fleet Warming Schedule</span>
            </h2>
            <p className="text-xs theme-text-muted mt-1">
              Pre-cache expected high-volume queries before morning traffic spikes.
            </p>
          </div>

          <div className="flex flex-col space-y-3">
            <div className="p-3 rounded-xl border border-[var(--border-color)] bg-[var(--bg-canvas)] text-xs flex justify-between items-center">
              <div>
                <span className="font-bold block text-[#ec7e00]">08:00 AM UTC (Daily Rush)</span>
                <span className="theme-text-muted">Top 500 stock market & news queries</span>
              </div>
              <span className="px-2 py-0.5 rounded bg-[rgba(236,126,0,0.15)] text-[#ec7e00] font-bold text-[10px]">
                Active Schedule
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
