"""Download the exact production encoder revision during image construction."""
from huggingface_hub import snapshot_download

snapshot_download(
    repo_id="sentence-transformers/all-MiniLM-L6-v2",
    revision="1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    local_dir="/app/model-cache/sbert",
    allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model", "*.vocab"],
)
