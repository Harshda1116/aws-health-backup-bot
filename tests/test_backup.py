import json
import zipfile
from app.health_backup import collect_system_metrics, create_backup_archive


def test_collect_system_metrics():
    metrics = collect_system_metrics()
    assert "cpu_percent" in metrics
    assert "memory_percent" in metrics
    assert "disk_percent" in metrics
    assert 0 <= metrics["disk_percent"] <= 100


def test_create_backup_archive(tmp_path):
    # Setup temporary log folder
    logs_dir = tmp_path / "logs"
    logs_dir.mkdir()
    (logs_dir / "test.log").write_text("sample log entry", encoding="utf-8")

    out_dir = tmp_path / "output"
    sample_metrics = {"cpu_percent": 12.5, "memory_percent": 45.0, "disk_percent": 30.0}

    archive_path = create_backup_archive(str(logs_dir), str(out_dir), sample_metrics)

    assert archive_path.exists()
    assert archive_path.suffix == ".zip"

    with zipfile.ZipFile(archive_path, "r") as zf:
        names = zf.namelist()
        assert "test.log" in names
        assert "system_health.json" in names
        health_data = json.loads(zf.read("system_health.json").decode("utf-8"))
        assert health_data["cpu_percent"] == 12.5