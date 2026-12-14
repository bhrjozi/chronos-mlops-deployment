import argparse
import os

from huggingface_hub import snapshot_download

MODEL_REPO = "amazon/chronos-2"
BASE_DIR = os.getenv("MODELS_DIR", "/app/models")


def download_chronos_model() -> None:
    os.makedirs(BASE_DIR, exist_ok=True)
    save_path = os.path.join(BASE_DIR, "chronos")
    print(f"Downloading Chronos-2 from {MODEL_REPO} to {save_path}...")
    snapshot_download(
        repo_id=MODEL_REPO,
        local_dir=save_path,
        ignore_patterns=["*.msgpack", "*.h5", "*.ot"],
    )
    print(f"Saved Chronos-2 to {save_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download Chronos-2 model weights for UniTS-Hub")
    parser.add_argument("--model", choices=["chronos"], default="chronos", help=argparse.SUPPRESS)
    parser.parse_args()
    download_chronos_model()
