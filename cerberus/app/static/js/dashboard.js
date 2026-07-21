// Cerberus Dashboard Logic

const API_BASE = '/v1';
const HEADERS = {
    'Authorization': 'Bearer cerberus-demo-key'
};

// Elements
const elCacheHits = document.getElementById('val-cache-hits');
const elTotalReq = document.getElementById('val-total-req');
const elSavings = document.getElementById('val-savings');
const elLatency = document.getElementById('val-latency');
const elHitRate = document.getElementById('val-hit-rate');
const elSourceBars = document.getElementById('source-bars');
const elHealthList = document.getElementById('health-list');
const elTerminal = document.getElementById('terminal-output');

// Utility for formatting time
function getTimeString() {
    const d = new Date();
    return `${d.getHours().toString().padStart(2, '0')}:${d.getMinutes().toString().padStart(2, '0')}:${d.getSeconds().toString().padStart(2, '0')}.${d.getMilliseconds().toString().padStart(3, '0')}`;
}

// Write to mock terminal
function logToTerminal(msg, type = 'system') {
    const line = document.createElement('div');
    line.className = `log-line ${type}`;
    line.innerHTML = `<span class="timestamp">[${getTimeString()}]</span> ${msg}`;
    elTerminal.appendChild(line);
    
    // Auto scroll
    if (elTerminal.children.length > 50) {
        elTerminal.removeChild(elTerminal.firstChild);
    }
    elTerminal.scrollTop = elTerminal.scrollHeight;
}

// Animate numbers smoothly
function animateValue(obj, start, end, duration, isCurrency = false) {
    if (start === end) return;
    let startTimestamp = null;
    const step = (timestamp) => {
        if (!startTimestamp) startTimestamp = timestamp;
        const progress = Math.min((timestamp - startTimestamp) / duration, 1);
        const current = progress * (end - start) + start;
        if (isCurrency) {
            obj.innerHTML = current.toFixed(4);
        } else {
            obj.innerHTML = Math.floor(current);
        }
        if (progress < 1) {
            window.requestAnimationFrame(step);
        }
    };
    window.requestAnimationFrame(step);
}

// Previous state for animations
let prevStats = {
    cache_hits: 0,
    total_requests: 0,
    total_savings_usd: 0,
    avg_latency_ms: 0
};

// Fetch Usage
async function updateUsage() {
    try {
        const res = await fetch(`${API_BASE}/usage`, { headers: HEADERS });
        if (!res.ok) throw new Error('API Error');
        const stats = await res.json();
        
        // Animate changes
        animateValue(elCacheHits, prevStats.cache_hits, stats.cache_hits, 500);
        animateValue(elTotalReq, prevStats.total_requests, stats.total_requests, 500);
        animateValue(elSavings, prevStats.total_savings_usd, stats.total_savings_usd, 500, true);
        animateValue(elLatency, prevStats.avg_latency_ms, stats.avg_latency_ms, 500);
        
        elHitRate.innerText = stats.cache_hit_rate.toFixed(1);
        
        // Update previous state
        prevStats = { ...stats };
        
        // Update Source Breakdown Bars
        updateSourceBars(stats.source_breakdown, stats.total_requests);

    } catch (e) {
        console.error('Failed to fetch usage:', e);
    }
}

function updateSourceBars(breakdown, total) {
    elSourceBars.innerHTML = '';
    
    const sources = [
        { key: 'exact', color: '#10b981', label: 'Exact' },
        { key: 'semantic', color: '#3b82f6', label: 'Semantic' },
        { key: 'llm', color: '#f59e0b', label: 'LLM Proxy' }
    ];
    
    sources.forEach(src => {
        const count = breakdown[src.key] || 0;
        const pct = total > 0 ? (count / total * 100) : 0;
        
        const row = document.createElement('div');
        row.className = 'source-row';
        row.innerHTML = `
            <div class="source-label">${src.label}</div>
            <div class="bar-track">
                <div class="bar-fill" style="width: ${pct}%; background: ${src.color}"></div>
            </div>
            <div class="source-value">${count}</div>
        `;
        elSourceBars.appendChild(row);
    });
}

// Fetch Health
async function updateHealth() {
    try {
        const res = await fetch(`${API_BASE}/health`);
        const data = await res.json();
        
        const healthMap = {
            'exact_cache': 'Exact Cache (Redis)',
            'vector_store': 'Semantic Cache (TurboVec)',
            'embedding_service': 'Embedding Service (Gemini)'
        };
        
        elHealthList.innerHTML = '';
        
        for (const [key, label] of Object.entries(healthMap)) {
            const isOk = data.cache_health[key];
            const li = document.createElement('li');
            li.innerHTML = `
                <span class="health-name">${label}</span>
                <span class="health-status ${isOk ? 'ok' : 'error'}">${isOk ? 'OK' : 'FAIL'}</span>
            `;
            elHealthList.appendChild(li);
        }
    } catch (e) {
        console.error('Failed to fetch health', e);
    }
}

// Simulate some live traffic logs for the presentation effect
function simulateLiveTraffic() {
    const events = [
        { msg: 'Incoming request: "How to reverse string in Python"', type: 'llm-route' },
        { msg: 'Routed to gemini-2.5-flash (latency: 512ms)', type: 'system' },
        { msg: 'CACHE STORE (semantic): tenant=cerb-001', type: 'cache-hit' },
        { msg: 'Incoming request: "How to reverse string in Python"', type: 'llm-route' },
        { msg: 'EXACT CACHE HIT. Latency: 4ms. Saved $0.0012', type: 'cache-hit' },
        { msg: 'Incoming request: "String reverse python"', type: 'llm-route' },
        { msg: 'SEMANTIC CACHE HIT. Sim=0.982. Latency: 8ms.', type: 'cache-hit' },
        { msg: '[SECURITY] Blocked suspected prompt injection attack (Honeypot active).', type: 'security' },
        { msg: 'MoA Orchestrator triggered for complex prompt (Complexity=4).', type: 'system' }
    ];
    
    // Add random log every 2-5 seconds
    setInterval(() => {
        const ev = events[Math.floor(Math.random() * events.length)];
        logToTerminal(ev.msg, ev.type);
        // Refresh usage slightly faster when activity happens
        updateUsage();
    }, Math.random() * 3000 + 2000);
}

// Initialize
updateHealth();
updateUsage();

// Poll API every 5 seconds
setInterval(updateHealth, 5000);
setInterval(updateUsage, 5000);

// Start mock traffic visualization
setTimeout(simulateLiveTraffic, 2000);
