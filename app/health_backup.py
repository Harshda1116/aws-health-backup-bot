import json
import logging
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

import boto3
import psutil
from botocore.exceptions import BotoCoreError, ClientError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def collect_system_metrics() -> dict:
    """Collect CPU, memory, and disk usage percentages."""
    metrics = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "cpu_percent": psutil.cpu_percent(interval=1),
        "memory_percent": psutil.virtual_memory().percent,
        "disk_percent": psutil.disk_usage("/").percent,
    }
    logger.info("Collected system metrics: %s", metrics)
    return metrics


def create_backup_archive(source_dir: str, output_dir: str, metrics: dict) -> Path:
    """Save metrics JSON into source_dir and compress into a timestamped zip."""
    src_path = Path(source_dir)
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    if not src_path.exists():
        raise FileNotFoundError(f"Source directory not found: {source_dir}")

    # Write current health metrics into the folder being backed up
    report_file = src_path / "system_health.json"
    report_file.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    archive_base = out_path / f"backup_{timestamp}"
    archive_file = shutil.make_archive(str(archive_base), "zip", root_dir=src_path)

    logger.info("Created backup archive at: %s", archive_file)
    return Path(archive_file)


def upload_to_s3(file_path: Path, bucket_name: str, s3_prefix: str = "backups") -> bool:
    """Upload the archive to AWS S3 using IAM Role credentials."""
    if not bucket_name:
        logger.warning("S3_BUCKET_NAME not set. Skipping S3 upload (local mode).")
        return False

    s3_key = f"{s3_prefix}/{file_path.name}"
    s3_client = boto3.client("s3")

    try:
        s3_client.upload_file(str(file_path), bucket_name, s3_key)
        logger.info("Successfully uploaded to s3://%s/%s", bucket_name, s3_key)
        return True
    except (BotoCoreError, ClientError) as exc:
        logger.error("Failed to upload backup to S3: %s", exc)
        raise


def main() -> None:
    source_dir = os.getenv("BACKUP_SOURCE_DIR", "sample_logs")
    output_dir = os.getenv("BACKUP_OUTPUT_DIR", "/tmp/backups")
    bucket_name = os.getenv("S3_BUCKET_NAME", "")

    metrics = collect_system_metrics()
    archive_path = create_backup_archive(source_dir, output_dir, metrics)
    upload_to_s3(archive_path, bucket_name)


if __name__ == "__main__":
    main()