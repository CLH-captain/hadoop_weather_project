"""
将 raw + warehouse 打包为 HDFS 上传目录。

在项目根目录执行:
  .venv\\Scripts\\python.exe bigdata/scripts/prepare_hdfs_bundle.py
  .venv\\Scripts\\python.exe bigdata/scripts/prepare_hdfs_bundle.py --no-raw
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'bigdata' / 'data'
RAW = DATA / 'raw'
WAREHOUSE = DATA / 'warehouse'
BUNDLE = DATA / 'hdfs_bundle'
REPORT = DATA / 'hdfs_bundle_report.json'


def dir_size_mb(path: Path) -> float:
    if not path.exists():
        return 0.0
    return round(sum(f.stat().st_size for f in path.rglob('*') if f.is_file()) / 1024 / 1024, 2)


def copy_csv_dir(src: Path, dst: Path) -> int:
    if not src.exists():
        return 0
    dst.mkdir(parents=True, exist_ok=True)
    count = 0
    for f in sorted(src.glob('*.csv')):
        shutil.copy2(f, dst / f.name)
        count += 1
    return count


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--no-raw', action='store_true', help='不复制 raw（仅 warehouse，体积更小）')
    args = parser.parse_args()

    if not WAREHOUSE.exists():
        print(f'ERROR: 未找到 {WAREHOUSE}')
        return 1

    if BUNDLE.exists():
        shutil.rmtree(BUNDLE)
    BUNDLE.mkdir(parents=True)

    layers: dict[str, int | float] = {}

    if not args.no_raw:
        for name in ('quotsoft_weather', 'quotsoft_air'):
            src = RAW / name
            dst = BUNDLE / 'ods' / 'raw' / name
            if src.exists():
                print(f'复制原始层 ods/raw/{name} ...')
                shutil.copytree(src, dst)
                layers[f'ods/raw/{name}'] = dir_size_mb(dst)

    dim_station = WAREHOUSE / 'dim' / 'dim_station.csv'
    dim_city = WAREHOUSE / 'dim' / 'dim_city.csv'
    if dim_station.exists():
        dst = BUNDLE / 'dim' / 'station'
        dst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dim_station, dst / 'dim_station.csv')
        layers['dim/station'] = dir_size_mb(dst)
        print(f'  dim/station')
    if dim_city.exists():
        dst = BUNDLE / 'dim' / 'city'
        dst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dim_city, dst / 'dim_city.csv')
        layers['dim/city'] = dir_size_mb(dst)
        print(f'  dim/city')

    mappings = [
        (WAREHOUSE / 'dwd' / 'weather' / 'hourly', BUNDLE / 'dwd' / 'weather' / 'hourly'),
        (WAREHOUSE / 'dwd' / 'weather' / 'daily_station', BUNDLE / 'dwd' / 'weather' / 'daily_station'),
        (WAREHOUSE / 'dwd' / 'weather' / 'daily_city', BUNDLE / 'dwd' / 'weather' / 'daily_city'),
        (WAREHOUSE / 'dwd' / 'air' / 'hourly', BUNDLE / 'dwd' / 'air' / 'hourly'),
        (WAREHOUSE / 'dwd' / 'air' / 'daily', BUNDLE / 'dwd' / 'air' / 'daily'),
    ]
    for src, dst in mappings:
        n = copy_csv_dir(src, dst)
        if n:
            print(f'  dwd/dim: {dst.relative_to(BUNDLE)} ({n} 个 CSV)')
            layers[str(dst.relative_to(BUNDLE))] = dir_size_mb(dst)

    for meta in ('manifest.json',):
        src = WAREHOUSE / meta
        if src.exists():
            shutil.copy2(src, BUNDLE / meta)

    ods_manifest = WAREHOUSE / 'ods' / 'ods_raw_manifest.json'
    if ods_manifest.exists():
        dst = BUNDLE / 'ods' / 'ods_raw_manifest.json'
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ods_manifest, dst)

    total_mb = dir_size_mb(BUNDLE)
    manifest = {}
    wh_manifest = WAREHOUSE / 'manifest.json'
    if wh_manifest.exists():
        manifest = json.loads(wh_manifest.read_text(encoding='utf-8'))

    report = {
        'bundle_dir': str(BUNDLE.relative_to(ROOT)),
        'total_mb': total_mb,
        'includes_raw': not args.no_raw,
        'layers_mb': layers,
        'warehouse_rows': manifest.get('total_detail_rows'),
        'meets_500mb': total_mb >= 500,
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f'\n打包完成: {BUNDLE.relative_to(ROOT)}')
    print(f'  总体积: {total_mb} MB')
    print(f'  含 raw: {"是" if not args.no_raw else "否"}')
    print(f'  [{"x" if report["meets_500mb"] else " "}] 体积 >= 500 MB')
    print('\n下一步:')
    print('  1. split_bundle_for_web.ps1 分卷上传数据到 Hive VM / Spark VM')
    print('  2. pack_vm_scripts.ps1 打包脚本上传')
    print('  3. Hive VM:  bash bigdata/run_hive_vm.sh')
    print('  4. Spark VM: bash bigdata/run_spark_vm.sh')
    return 0


if __name__ == '__main__':
    sys.exit(main())
