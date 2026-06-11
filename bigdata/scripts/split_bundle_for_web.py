"""
将 hdfs_bundle 打成 tar 并按 500MB 分卷，供普开网页上传。

用法（项目根目录）:
  python bigdata/scripts/split_bundle_for_web.py
  python bigdata/scripts/split_bundle_for_web.py --chunk-mb 500
"""
from __future__ import annotations

import argparse
import json
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "bigdata" / "data" / "hdfs_bundle"
OUT_DIR = ROOT / "bigdata" / "data" / "hdfs_bundle_parts"
CHUNK_BYTES_DEFAULT = 500 * 1024 * 1024


def split_file(src: Path, chunk_bytes: int) -> list[str]:
    parts: list[str] = []
    with src.open("rb") as f:
        idx = 1
        while True:
            chunk = f.read(chunk_bytes)
            if not chunk:
                break
            part_name = f"{src.name}.part{idx:03d}"
            part_path = OUT_DIR / part_name
            part_path.write_bytes(chunk)
            parts.append(part_name)
            idx += 1
    return parts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--chunk-mb", type=int, default=500)
    args = parser.parse_args()
    chunk_bytes = args.chunk_mb * 1024 * 1024

    if not BUNDLE.exists():
        print(f"ERROR: 未找到 {BUNDLE}")
        return 1

    if OUT_DIR.exists():
        for p in OUT_DIR.iterdir():
            if p.is_file():
                p.unlink()
    else:
        OUT_DIR.mkdir(parents=True)

    archive = OUT_DIR / "hdfs_bundle.tar"
    print(f"打包 tar: {archive.name} ...")
    with tarfile.open(archive, "w") as tar:
        tar.add(BUNDLE, arcname="hdfs_bundle")

    archive_mb = round(archive.stat().st_size / 1024 / 1024, 2)
    print(f"  tar 体积: {archive_mb} MB，开始分卷 ({args.chunk_mb} MB/卷) ...")

    parts = split_file(archive, chunk_bytes)
    archive.unlink()

    manifest = {
        "archive": "hdfs_bundle.tar",
        "chunk_mb": args.chunk_mb,
        "parts": parts,
        "total_parts": len(parts),
        "reassemble_cmd": "cat hdfs_bundle.tar.part* > hdfs_bundle.tar",
        "extract_cmd": "tar xf hdfs_bundle.tar -C ~/hadoop_project/bigdata/data/",
    }
    (OUT_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"\n完成: {OUT_DIR.relative_to(ROOT)}")
    print(f"  共 {len(parts)} 个分卷，请全部上传到 master ~/bundle_parts/")
    for p in parts:
        size_mb = round((OUT_DIR / p).stat().st_size / 1024 / 1024, 1)
        print(f"    {p}  ({size_mb} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
