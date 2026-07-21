use axum::{
    body::Body,
    extract::Request,
    http::{HeaderValue, StatusCode, Uri},
    response::Response,
};
use reqwest::Client;
use std::str::FromStr;
use tracing::{info, error};

pub async fn proxy_handler(mut req: Request) -> Result<Response, StatusCode> {
    let client = Client::new();
    
    // The Python ML sidecar runs on port 8001
    let python_sidecar_url = "http://127.0.0.1:8001";
    
    let path = req.uri().path();
    let path_query = req
        .uri()
        .path_and_query()
        .map(|v| v.as_str())
        .unwrap_or(path);

    let uri = format!("{}{}", python_sidecar_url, path_query);
    info!("Proxying request to {}", uri);

    // Forward the request exactly as is, but we also pass the injected headers
    // (like X-Tenant-ID from the auth middleware)
    
    let method = req.method().clone();
    
    let mut proxy_req = client.request(method, &uri);
    
    for (name, value) in req.headers() {
        // We drop the host header so reqwest sets it correctly
        if name != axum::http::header::HOST {
            proxy_req = proxy_req.header(name, value);
        }
    }

    // Convert axum body to reqwest body
    let body_bytes = axum::body::to_bytes(req.into_body(), usize::MAX)
        .await
        .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;
        
    proxy_req = proxy_req.body(body_bytes);

    let proxy_res = proxy_req.send().await.map_err(|e| {
        error!("Failed to proxy request: {}", e);
        StatusCode::BAD_GATEWAY
    })?;

    // Build the Axum response from the Reqwest response
    let mut response_builder = Response::builder().status(proxy_res.status());
    
    for (name, value) in proxy_res.headers() {
        response_builder = response_builder.header(name, value);
    }
    
    let body_bytes = proxy_res.bytes().await.map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;
    
    response_builder
        .body(Body::from(body_bytes))
        .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)
}
