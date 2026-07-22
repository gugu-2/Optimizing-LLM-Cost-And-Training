# Replace Qdrant with Turbovec

The user requested adding `turbovec` (a high-performance, purely local vector index using Google's TurboQuant). Since Cerberus currently relies on a containerized Qdrant instance for its Semantic Cache, replacing Qdrant with `turbovec` will drastically reduce memory overhead (to ~4GB for 10M vectors) and make Cerberus fully self-contained without needing a separate vector DB service.

## User Review Required

> [!WARNING]
> Replacing Qdrant means we will lose any currently cached semantic vectors inside the Qdrant Docker container. The new cache will start fresh. Is this acceptable?

> [!IMPORTANT]
> `turbovec` requires `numpy` (already installed) and will save its vector index directly to the local filesystem (e.g., `data/semantic_cache.tvim`) along with a JSON dictionary of the payloads. We will remove Qdrant from the `docker-compose.yml`.

## Open Questions

None at this moment.

## Proposed Changes

### Cache Engine
Update the Semantic Cache to utilize `turbovec`'s `IdMapIndex`.

#### [MODIFY] [engine.py](file:///C:/Users/majip/Downloads/llm%20stored%20data/cerberus/app/cache/engine.py)
- Remove `QdrantVectorStore`.
- Implement `TurboVecStore`:
  - Initialize `IdMapIndex(dim=768, bit_width=4)` (using 4-bit quantization as recommended).
  - Add persistence: load from/write to `data/semantic_cache.tvim` and `data/semantic_payloads.json` to ensure the cache survives reboots.
  - Implement `search()` using `allowlist` to filter by `tenant_id` at the SIMD level.
- Update `CacheOrchestrator` to instantiate `TurboVecStore` instead of `QdrantVectorStore`.

### Docker Configuration
Remove the external Qdrant dependency.

#### [MODIFY] [docker-compose.yml](file:///C:/Users/majip/Downloads/llm%20stored%20data/cerberus/docker-compose.yml)
- Delete the `qdrant` service.
- Delete the `qdrantdata` volume.

### Dependencies

#### [MODIFY] [requirements.txt](file:///C:/Users/majip/Downloads/llm%20stored%20data/cerberus/requirements.txt)
- Add `turbovec==0.8.0`.

## Verification Plan

### Automated Tests
- Run `tests/test_smoke.py` to ensure the overall pipeline works with `turbovec`.
- Test that Semantic Cache hits are properly retrieved and that filtering by `tenant_id` works using `IdMapIndex.search(allowlist=...)`.

### Manual Verification
- We will monitor `app/cache/engine.py`'s memory profile and verify that `semantic_cache.tvim` is properly written to disk.
