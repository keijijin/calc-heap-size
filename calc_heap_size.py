#!/usr/bin/env python3
"""
ヒープサイズ算出プログラム

使用方法:
    python calc_heap_size.py <TPS>
    または
    python calc_heap_size.py --tps <TPS> [オプション]

例:
    python calc_heap_size.py 368
    python calc_heap_size.py --tps 100 --p95 0.15 --footprint 0.6
"""

import argparse
import math
import sys


# デフォルトの固定値（Camel+Spring Boot構成の現実的な値）
DEFAULT_P95_TIME = 0.1  # p95サービス時間（秒）
DEFAULT_FOOTPRINT = 2.0  # 1リクエスト当たりの実効フットプリント（MB）※推奨の保守的スタート
DEFAULT_L0 = 500  # ベースの常駐ライブセット（MB）※推奨の保守的スタート
DEFAULT_SAFETY = 2.0  # 安全係数
UNIT_MB = 256  # 切り上げ単位（MB）


def calculate_heap_size(tps, p95_time=DEFAULT_P95_TIME, footprint=DEFAULT_FOOTPRINT,
                       l0=DEFAULT_L0, safety=DEFAULT_SAFETY, unit=UNIT_MB):
    """
    ヒープサイズを算出する
    
    Args:
        tps (float): TPS（Transactions Per Second）
        p95_time (float): p95サービス時間（秒）
        footprint (float): 1リクエスト当たりの実効フットプリント（MB）
        l0 (float): ベースの常駐ライブセット（MB）
        safety (float): 安全係数
        unit (int): 切り上げ単位（MB）
    
    Returns:
        dict: 算出結果
            - concurrency (float): 並行度N
            - heap_raw (float): 切り上げ前のヒープサイズ（MB）
            - heap_mb (int): 切り上げ後のヒープサイズ（MB）
            - heap_gb (float): ヒープサイズ（GB）
            - heap_jvm_arg (str): JVM引数形式
    """
    # 1. 並行度Nを計算
    concurrency = tps * p95_time
    
    # 2. ヒープサイズを計算
    heap_raw = (l0 + concurrency * footprint) * safety
    
    # 3. 指定単位で切り上げ
    heap_mb = math.ceil(heap_raw / unit) * unit
    
    # 4. GB換算
    heap_gb = heap_mb / 1024
    
    # 5. JVM引数形式
    heap_jvm_arg = f"{heap_mb}m"
    if heap_gb >= 1 and heap_mb % 1024 == 0:
        heap_jvm_arg = f"{int(heap_gb)}G"
    
    return {
        'concurrency': concurrency,
        'heap_raw': heap_raw,
        'heap_mb': heap_mb,
        'heap_gb': heap_gb,
        'heap_jvm_arg': heap_jvm_arg
    }


def format_result(tps, result, p95_time, footprint, l0, safety):
    """
    結果を整形して出力
    """
    output = []
    output.append("=" * 60)
    output.append("ヒープサイズ算出結果")
    output.append("=" * 60)
    output.append("")
    output.append("■ 入力パラメータ")
    output.append(f"  TPS（Transactions Per Second）: {tps:>10.2f}")
    output.append(f"  p95サービス時間（秒）        : {p95_time:>10.2f}")
    output.append(f"  フットプリント（MB/req）     : {footprint:>10.2f}")
    output.append(f"  ベースライブセット L0（MB）  : {l0:>10.2f}")
    output.append(f"  安全係数（Safety）           : {safety:>10.2f}")
    output.append("")
    output.append("■ 算出結果")
    output.append(f"  並行度 N = TPS × p95         : {result['concurrency']:>10.2f}")
    output.append(f"  ヒープ概算（切り上げ前）     : {result['heap_raw']:>10.2f} MB")
    output.append(f"  ヒープサイズ（256MB単位）    : {result['heap_mb']:>10d} MB")
    output.append(f"                               : {result['heap_gb']:>10.2f} GB")
    output.append("")
    output.append("■ JVM引数（Xms=Xmx）")
    output.append(f"  -Xms{result['heap_jvm_arg']} -Xmx{result['heap_jvm_arg']}")
    output.append("")
    output.append("=" * 60)
    output.append("")
    output.append("【算出式】")
    output.append("  N = TPS × p95[s]")
    output.append("  Heap ≈ (L0 + N × F) × Safety（256MB単位切り上げ）")
    output.append("=" * 60)
    
    return "\n".join(output)


def main():
    """
    メイン処理
    """
    parser = argparse.ArgumentParser(
        description='ヒープサイズ算出プログラム',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  %(prog)s 368
  %(prog)s --tps 100 --p95 0.15 --footprint 0.6
  %(prog)s --tps 146 --l0 400 --safety 1.8

デフォルト値（推奨の保守的スタート）:
  p95サービス時間: 0.1秒（100ms）
  フットプリント: 2.0MB（Camel+Spring Boot構成の現実的な値）
  ベースライブセット: 500MB（フレームワーク常駐+余白）
  安全係数: 2.0
        """
    )
    
    parser.add_argument(
        'tps',
        nargs='?',
        type=float,
        help='TPS（Transactions Per Second）'
    )
    parser.add_argument(
        '--tps',
        dest='tps_named',
        type=float,
        help='TPS（Transactions Per Second）'
    )
    parser.add_argument(
        '--p95',
        type=float,
        default=DEFAULT_P95_TIME,
        help=f'p95サービス時間（秒）[デフォルト: {DEFAULT_P95_TIME}]'
    )
    parser.add_argument(
        '--footprint',
        type=float,
        default=DEFAULT_FOOTPRINT,
        help=f'1リクエスト当たりの実効フットプリント（MB）[デフォルト: {DEFAULT_FOOTPRINT}]'
    )
    parser.add_argument(
        '--l0',
        type=float,
        default=DEFAULT_L0,
        help=f'ベースの常駐ライブセット（MB）[デフォルト: {DEFAULT_L0}]'
    )
    parser.add_argument(
        '--safety',
        type=float,
        default=DEFAULT_SAFETY,
        help=f'安全係数[デフォルト: {DEFAULT_SAFETY}]'
    )
    parser.add_argument(
        '--batch',
        action='store_true',
        help='バッチモード（ヒープサイズのみ出力）'
    )
    
    args = parser.parse_args()
    
    # TPSの取得（位置引数または名前付き引数）
    tps = args.tps if args.tps is not None else args.tps_named
    
    if tps is None:
        parser.print_help()
        sys.exit(1)
    
    if tps <= 0:
        print("エラー: TPSは正の数でなければなりません", file=sys.stderr)
        sys.exit(1)
    
    # ヒープサイズを算出
    result = calculate_heap_size(
        tps=tps,
        p95_time=args.p95,
        footprint=args.footprint,
        l0=args.l0,
        safety=args.safety
    )
    
    # 結果を出力
    if args.batch:
        print(result['heap_jvm_arg'])
    else:
        output = format_result(tps, result, args.p95, args.footprint, args.l0, args.safety)
        print(output)


if __name__ == '__main__':
    main()

