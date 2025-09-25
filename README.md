## ScoreVision Base Miner (GPU only)

Minimal FastAPI miner that downloads an encrypted challenge video, receives a decryption key, decrypts, runs soccer inference, and returns a JSON result. After success, it cleans up encrypted and decrypted files per challenge.

### Requirements (recommended)
- NVIDIA GPU: at least 1× RTX 4090
- CUDA: 12.x (container base uses CUDA 12.2 runtime)
- NVIDIA Container Toolkit with `nvidia` runtime configured
- Docker and Docker Compose

### Models
Place baseline YOLO models under `scorevision/base_miner/models/` (mounted into the container). Expected relative paths:
- `baseline/football-player-detection.pt`
- `baseline/football-pitch-detection.pt`
- `baseline/football-ball-detection.pt`

`docker-compose.yml` mounts `./models` to `/app/models` read-only inside the container.

### Run (GPU only)
```bash
docker compose -f scorevision/base_miner/docker-compose.yml up --build
```
The service listens on `http://localhost:8102`.

If you are running functional tests that host data on your machine, Linux users should ensure the container can reach your host via `host.docker.internal`. The compose file includes:
```yaml
extra_hosts:
  - "host.docker.internal:host-gateway"
```

### Environment variables
- `BASE_MINER_STORAGE` (default `<repo>/data/base_miner`)
- `BASE_MINER_MODELS_ROOT` (default `<repo>/scorevision/base_miner/models`)
- `BASE_MINER_PLAYER_MODEL` (default `baseline/football-player-detection.pt`)
- `BASE_MINER_PITCH_MODEL` (default `baseline/football-pitch-detection.pt`)
- `BASE_MINER_BALL_MODEL` (default `baseline/football-ball-detection.pt`)
- `BASE_MINER_TEST_MODE` (default `0`): set to `1` to use the lightweight dummy model path for tests

Note: CPU mode and the CPU Dockerfile have been removed; this project targets NVIDIA GPUs only.

### Endpoints
- POST `/download`
  - Body: `{ "challenge_id": "<id>", "url": "https://..." }`
  - Action: downloads bytes to `<repo>/data/base_miner/<id>/encrypted.bin`
  - Response: `{ "challenge_id": "<id>", "downloaded": true }`

- POST `/challenge/soccer`
  - Body: `{ "challenge_id": "<id>", "key_b64": "...", "nonce_b64": "..." }`
  - Action: decrypts to `<repo>/data/base_miner/<id>/decrypted.mp4`, runs inference, returns results JSON
  - Response: `{ "challenge_id": "<id>", "results": { "frames": [...], "processing_time": <seconds> } }`
  - Cleanup: removes challenge artifacts.

### Functional tests (from host)
Run from `tests/functional_tests/` while the container is up:
- `test_flow.py` end-to-end test (serves encrypted data on host):
  ```bash
  TEST_DOWNLOAD_URL=http://host.docker.internal:8901/enc python test_flow.py
  ```
- `test_download.py` only the download step:
  ```bash
  TEST_DOWNLOAD_URL=http://host.docker.internal:8901/enc python test_download.py
  ```
- `test_inference.py` runs after download, using saved `key.b64` and `nonce.b64`:
  ```bash
  python test_inference.py
  ```

If `host.docker.internal` does not resolve, use your Docker bridge gateway IP (often `172.17.0.1`).

### Curl examples
1) Download step:
```bash
curl -X POST http://localhost:8102/download \
  -H 'content-type: application/json' \
  -d '{"challenge_id":"1234","url":"http://host.docker.internal:8901/enc"}'
```

2) Decrypt + process step:
```bash
curl -X POST http://localhost:8102/challenge/soccer \
  -H 'content-type: application/json' \
  -d '{"challenge_id":"1234","key_b64":"<k>","nonce_b64":"<n>"}'
```
