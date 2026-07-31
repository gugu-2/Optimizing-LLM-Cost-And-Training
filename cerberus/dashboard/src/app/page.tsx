"use client";

import { useEffect, useState } from "react";
import {
  Zap,
  Clock,
  DollarSign,
  Layers,
  ArrowUpRight,
  TrendingUp,
  Server,
  Activity,
} from "lucide-react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

interface TelemetryPoint {
  time: string;
  latency: number;
  requests: number;
}

export default function OverviewPage() {
  const [telemetry, setTelemetry] = useState<TelemetryPoint[]>([
    { time: "10:00", latency: 2.1, requests: 120 },
    { time: "10:05", latency: 1.8, requests: 240 },
    { time: "10:10", latency: 0.9, requests: 380 },
    { time: "10:15", latency: 0.7, requests: 490 },
    { time: "10:20", latency: 0.8, requests: 610 },
    { time: "10:25", latency: 0.75, requests: 750 },
  ]);

  const [stats, setStats] = useState({
    totalRequests: "1,284,920",
    cacheHitRate: "64.8%",
    avgLatency: "0.82ms",
    costSaved: "$14,290.50",
  });

  return (
    <div className="flex flex-col space-y-8 max-w-7xl mx-auto">
      {/* Top Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight">
            System Overview & Telemetry
          </h1>
          <p className="text-sm theme-text-muted mt-1">
            Real-time performance metrics, SIMD vector cache hit rates, and compute savings.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <span className="px-3 py-1.5 rounded-xl theme-card text-xs font-bold flex items-center space-x-2">
            <span className="w-2 h-2 rounded-full bg-[#00a87e]"></span>
            <span>Cluster Status: Operational</span>
          </span>
        </div>
      </div>

      {/* Primary KPI Grid (4 Cards) */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
        {/* Total Requests */}
        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase tracking-wider">
            <span>Total Requests</span>
            <Server size={18} className="text-[#494fdf]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black">{stats.totalRequests}</span>
            <div className="flex items-center space-x-1 text-[#00a87e] text-xs font-bold mt-2">
              <TrendingUp size={14} />
              <span>+18.4% this week</span>
            </div>
          </div>
        </div>

        {/* Cache Hit Rate */}
        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase tracking-wider">
            <span>TurboVec Hit Rate</span>
            <Layers size={18} className="text-[#00a87e]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black text-[#00a87e]">{stats.cacheHitRate}</span>
            <div className="flex items-center space-x-1 text-[#00a87e] text-xs font-bold mt-2">
              <ArrowUpRight size={14} />
              <span>832,104 requests cached</span>
            </div>
          </div>
        </div>

        {/* Average Latency */}
        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase tracking-wider">
            <span>Avg Latency</span>
            <Clock size={18} className="text-[#ec7e00]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black">{stats.avgLatency}</span>
            <div className="flex items-center space-x-1 text-[#00a87e] text-xs font-bold mt-2">
              <span>99.2% sub-millisecond</span>
            </div>
          </div>
        </div>

        {/* Cost Savings */}
        <div className="p-6 rounded-2xl theme-card flex flex-col justify-between shadow-sm">
          <div className="flex items-center justify-between theme-text-muted text-xs font-bold uppercase tracking-wider">
            <span>Cost Savings</span>
            <DollarSign size={18} className="text-[#494fdf]" />
          </div>
          <div className="mt-4">
            <span className="text-3xl font-black text-[#494fdf]">{stats.costSaved}</span>
            <div className="flex items-center space-x-1 text-[#494fdf] text-xs font-bold mt-2">
              <span>78.4% total API bill reduction</span>
            </div>
          </div>
        </div>
      </div>

      {/* Latency & Traffic Telemetry Chart */}
      <div className="p-6 rounded-2xl theme-card shadow-sm flex flex-col space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-lg font-bold">Latency vs Request Volume</h2>
            <p className="text-xs theme-text-muted">
              Sub-millisecond SIMD cache hits maintaining low latency during traffic spikes.
            </p>
          </div>
          <div className="flex items-center space-x-4 text-xs font-bold">
            <div className="flex items-center space-x-1.5">
              <span className="w-3 h-3 rounded-full bg-[#494fdf]"></span>
              <span>Latency (ms)</span>
            </div>
          </div>
        </div>

        <div className="h-72 w-full pt-4">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={telemetry}>
              <defs>
                <linearGradient id="colorLatency" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#494fdf" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#494fdf" stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="time" stroke="#8d969e" fontSize={12} tickLine={false} />
              <YAxis stroke="#8d969e" fontSize={12} tickLine={false} unit="ms" />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#16181a",
                  borderColor: "rgba(255,255,255,0.1)",
                  borderRadius: "12px",
                  color: "#fff",
                }}
              />
              <Area
                type="monotone"
                dataKey="latency"
                stroke="#494fdf"
                strokeWidth={3}
                fillOpacity={1}
                fill="url(#colorLatency)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
