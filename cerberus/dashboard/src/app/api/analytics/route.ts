import { NextResponse } from 'next/server';

const SIDECAR_URL = process.env.PYTHON_SIDECAR_URL || 'http://localhost:8001';

function generateMockData() {
  const history = Array.from({ length: 30 }).map((_, i) => ({
    date: new Date(Date.now() - (29 - i) * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
    requests: Math.floor(Math.random() * 50000) + 10000,
    cacheHits: Math.floor(Math.random() * 40000) + 5000,
  }));

  const totalRequests = history.reduce((sum, day) => sum + day.requests, 0);
  const totalHits = history.reduce((sum, day) => sum + day.cacheHits, 0);
  const hitRate = ((totalHits / totalRequests) * 100).toFixed(1);
  const moneySaved = (totalHits * 0.002).toFixed(2);

  return {
    kpis: {
      totalRequests,
      cacheHits: totalHits,
      hitRate: `${hitRate}%`,
      moneySaved: `$${moneySaved}`,
      avgLatency: '1.2ms',
      activeTenants: 142
    },
    history,
    source: 'mock',
  };
}

export async function GET() {
  try {
    // Try to fetch live data from the Python sidecar
    const resp = await fetch(`${SIDECAR_URL}/api/dashboard-data`, {
      next: { revalidate: 5 }, // cache for 5 seconds
      signal: AbortSignal.timeout(2000), // 2-second timeout
    });

    if (!resp.ok) throw new Error(`Sidecar returned ${resp.status}`);

    const data = await resp.json();

    // Transform the sidecar response into our frontend shape
    const stats = data.stats || {};
    const recent = data.recent_requests || [];

    // Build a 30-day mock history for the chart (sidecar doesn't expose this yet)
    const history = Array.from({ length: 30 }).map((_, i) => ({
      date: new Date(Date.now() - (29 - i) * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
      requests: Math.floor(Math.random() * 50000) + 10000,
      cacheHits: Math.floor(Math.random() * 40000) + 5000,
    }));

    return NextResponse.json({
      kpis: {
        totalRequests: stats.total_requests ?? 0,
        cacheHits: stats.cache_hits ?? 0,
        hitRate: `${stats.cache_hit_rate ?? 0}%`,
        moneySaved: `$${stats.total_savings_usd ?? '0.00'}`,
        avgLatency: `${stats.avg_latency_ms ?? '0'}ms`,
        activeTenants: data.tenant_analytics?.length ?? 1,
      },
      history,
      recentRequests: recent,
      source: 'live',
    });

  } catch {
    // Sidecar is offline — fall back to mock data gracefully
    return NextResponse.json(generateMockData());
  }
}
