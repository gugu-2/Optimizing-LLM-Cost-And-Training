use axum::{
    extract::Request,
    http::{HeaderValue, StatusCode},
    middleware::Next,
    response::Response,
};
use std::collections::HashMap;
use std::sync::Arc;
use tokio::sync::RwLock;
use tracing::warn;

// Mock Tenant Store
pub struct TenantStore {
    api_keys: HashMap<String, String>,
}

impl TenantStore {
    pub fn new() -> Self {
        let mut api_keys = HashMap::new();
        // Mock tenants
        api_keys.insert("Bearer sk-cerberus-12345".to_string(), "tenant-demo-123".to_string());
        api_keys.insert("Bearer sk-corp-999".to_string(), "tenant-corp-999".to_string());
        Self { api_keys }
    }

    pub fn get_tenant(&self, token: &str) -> Option<String> {
        self.api_keys.get(token).cloned()
    }
}

pub type SharedTenantStore = Arc<RwLock<TenantStore>>;

pub async fn auth_middleware(
    mut req: Request,
    next: Next,
) -> Result<Response, StatusCode> {
    let auth_header = req.headers().get("authorization");

    let tenant_id = match auth_header {
        Some(token) => {
            let token_str = token.to_str().unwrap_or("");
            // In production, this would query a Redis cache or Postgres DB
            if token_str == "Bearer sk-cerberus-12345" {
                "tenant-demo-123".to_string()
            } else if token_str == "Bearer sk-corp-999" {
                "tenant-corp-999".to_string()
            } else {
                warn!("Invalid API Key attempting access");
                return Err(StatusCode::UNAUTHORIZED);
            }
        }
        None => {
            // No auth header - we allow anonymous for local testing but track it as anonymous
            "tenant-anonymous".to_string()
        }
    };

    // Inject tenant ID so the proxy can pass it to the Python sidecar
    if let Ok(tenant_val) = HeaderValue::from_str(&tenant_id) {
        req.headers_mut().insert("x-tenant-id", tenant_val);
    }

    Ok(next.run(req).await)
}
