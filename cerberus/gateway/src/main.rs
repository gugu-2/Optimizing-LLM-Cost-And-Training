mod auth;
mod rate_limit;
mod proxy;

use axum::{
    middleware,
    routing::any,
    Router,
};
use std::net::SocketAddr;
use tracing::info;
use tower_http::trace::TraceLayer;
use uuid::Uuid;

#[tokio::main]
async fn main() {
    // Initialize tracing
    tracing_subscriber::fmt::init();

    // The router that applies auth, rate limit, and then forwards
    let app = Router::new()
        // We forward all routes to the proxy handler
        .route("/*path", any(proxy::proxy_handler))
        // Apply Rate Limiting Middleware
        .layer(middleware::from_fn(rate_limit::rate_limit_middleware))
        // Apply Authentication Middleware
        .layer(middleware::from_fn(auth::auth_middleware))
        // Add a Request ID to every request for tracing
        .layer(tower_http::set_header::SetResponseHeaderLayer::overriding(
            axum::http::header::HeaderName::from_static("x-request-id"),
            |_req: &axum::http::Request<_>| {
                let uuid = Uuid::new_v4().to_string();
                axum::http::HeaderValue::try_from(uuid).unwrap()
            },
        ))
        .layer(TraceLayer::new_for_http());

    // Run the high-performance Axum edge node on port 8000
    let addr = SocketAddr::from(([0, 0, 0, 0], 8000));
    info!("[CERBERUS RUST GATEWAY] Edge node listening on {}", addr);
    
    let listener = tokio::net::TcpListener::bind(addr).await.unwrap();
    axum::serve(listener, app).await.unwrap();
}
