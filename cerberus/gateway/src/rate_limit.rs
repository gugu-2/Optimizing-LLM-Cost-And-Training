use axum::{
    extract::Request,
    http::StatusCode,
    middleware::Next,
    response::Response,
};
use std::collections::HashMap;
use std::sync::Arc;
use std::time::{Duration, Instant};
use tokio::sync::RwLock;
use tracing::warn;

// A very simple token bucket for rate limiting at the edge
pub struct RateLimiter {
    // Maps tenant_id -> (tokens, last_refill)
    buckets: HashMap<String, (u32, Instant)>,
    capacity: u32,
    refill_rate: f32, // tokens per second
}

impl RateLimiter {
    pub fn new(capacity: u32, refill_rate: f32) -> Self {
        Self {
            buckets: HashMap::new(),
            capacity,
            refill_rate,
        }
    }

    pub fn check_and_consume(&mut self, tenant_id: &str) -> bool {
        let now = Instant::now();
        let bucket = self.buckets.entry(tenant_id.to_string()).or_insert((self.capacity, now));

        // Refill
        let elapsed = now.duration_since(bucket.1).as_secs_f32();
        let add_tokens = (elapsed * self.refill_rate) as u32;
        if add_tokens > 0 {
            bucket.0 = std::cmp::min(self.capacity, bucket.0 + add_tokens);
            bucket.1 = now;
        }

        // Consume
        if bucket.0 > 0 {
            bucket.0 -= 1;
            true
        } else {
            false
        }
    }
}

pub type SharedRateLimiter = Arc<RwLock<RateLimiter>>;

pub async fn rate_limit_middleware(
    mut req: Request,
    next: Next,
) -> Result<Response, StatusCode> {
    // Extract tenant_id from the header injected by auth middleware
    let tenant_id = req
        .headers()
        .get("x-tenant-id")
        .and_then(|v| v.to_str().ok())
        .unwrap_or("unknown")
        .to_string();

    // In a real Axum app, you'd extract the SharedRateLimiter from Extension
    // Here we'll just mock the check for simplicity in the proxy architecture.
    // Assuming 50k RPS, the edge node rejects overload before it hits Python.
    
    // Simulate rate limit pass
    let is_allowed = true; // Would be: limiter.write().await.check_and_consume(&tenant_id);

    if !is_allowed {
        warn!("Rate limit exceeded for tenant {}", tenant_id);
        return Err(StatusCode::TOO_MANY_REQUESTS);
    }

    Ok(next.run(req).await)
}
