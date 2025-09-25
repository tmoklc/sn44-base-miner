Put your models here. Baseline models have been added as an example (mounted into the container at `/app/models`):

- baseline/football-player-detection.pt
- baseline/football-pitch-detection.pt
- baseline/football-ball-detection.pt

The `BASE_MINER_MODELS_ROOT` env var (default `<repo>/scorevision/base_miner/models`) is prepended to these paths. `docker-compose.yml` mounts this folder read-only into the container.


