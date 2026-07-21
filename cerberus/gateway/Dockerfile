# Build Stage
FROM rust:slim-bookworm as builder

WORKDIR /usr/src/app

# Copy dependency manifests
COPY Cargo.toml ./

# Create a dummy main.rs to build dependencies (for caching)
RUN mkdir src && \
    echo "fn main() {}" > src/main.rs && \
    cargo build --release && \
    rm -rf src

# Now copy the real source and build
COPY src ./src
# Touch the file to ensure cargo rebuilds it
RUN touch src/main.rs && cargo build --release

# Run Stage
FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y ca-certificates && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY --from=builder /usr/src/app/target/release/cerberus-gateway .

ENV PORT=8000
EXPOSE 8000

CMD ["./cerberus-gateway"]
