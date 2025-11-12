#!/usr/bin/env python3
"""
複数のJARファイルに対してヒープサイズを一括算出するプログラム

使用方法:
    python batch_calc.py <CSVファイル>
    または
    python batch_calc.py  # 標準的なJARリストで計算
    または
    python batch_calc.py --profile <プロファイル名>
"""

import argparse
import sys
from calc_heap_size import calculate_heap_size, DEFAULT_P95_TIME, DEFAULT_FOOTPRINT, DEFAULT_L0, DEFAULT_SAFETY


# デフォルトのJARリスト（サンプル）
DEFAULT_JARS = [
    {"jar": "app001.jar", "tps": 368},
    {"jar": "app002.jar", "tps": 146},
    {"jar": "app003.jar", "tps": 100},
    {"jar": "app004.jar", "tps": 68},
    {"jar": "app005.jar", "tps": 31},
    {"jar": "app006.jar", "tps": 27},
    {"jar": "app007.jar", "tps": 10},
    {"jar": "app008.jar", "tps": 10},
    {"jar": "app009.jar", "tps": 10},
]

# プロファイル定義
PROFILES = {
    'default': {
        'name': '推奨の保守的スタート（デフォルト）',
        'l0': 500,
        'footprint': 2.0,
        'safety': 2.0,
        'description': 'Camel+Spring Boot構成の現実的な初期値'
    },
    'large': {
        'name': '大きめペイロード／ルート多め想定',
        'l0': 800,
        'footprint': 4.0,
        'safety': 2.0,
        'description': '大容量メッセージ、複雑な変換、ルート多数の場合'
    },
    'conservative': {
        'name': '最も保守的（安全重視）',
        'l0': 800,
        'footprint': 4.0,
        'safety': 2.5,
        'description': 'ピーキーな負荷、未知のアプリケーション向け'
    },
    'light': {
        'name': '軽量構成（非推奨）',
        'l0': 300,
        'footprint': 0.5,
        'safety': 2.0,
        'description': '※実運用には軽すぎる可能性あり。検証用のみ'
    }
}


def format_table(jars_data, p95_time, footprint, l0, safety, profile_name=None):
    """
    結果をテーブル形式で出力
    """
    output = []
    output.append("=" * 95)
    output.append("ヒープサイズ一括算出結果")
    output.append("=" * 95)
    output.append("")
    
    if profile_name:
        output.append(f"■ プロファイル: {profile_name}")
        output.append("")
    
    output.append("■ 共通パラメータ（デフォルト値、JAR別設定で上書き可能）")
    output.append(f"  p95サービス時間（秒）        : {p95_time}")
    output.append(f"  フットプリント（MB/req）     : {footprint}")
    output.append(f"  ベースライブセット L0（MB）  : {l0}")
    output.append(f"  安全係数（Safety）           : {safety}")
    output.append("")
    output.append("■ 算出結果")
    output.append("")
    
    # ヘッダー（幅を調整）
    header = f"| {'JAR':<12} | {'TPS/台':>8} | {'L0':>6} | {'F':>5} | {'S':>4} | {'並行度N':>8} | {'ヒープサイズ':>20} |"
    separator = "|" + "-" * 14 + "|" + "-" * 10 + "|" + "-" * 8 + "|" + "-" * 7 + "|" + "-" * 6 + "|" + "-" * 10 + "|" + "-" * 22 + "|"
    
    output.append(separator)
    output.append(header)
    output.append(separator)
    
    # データ行
    for item in jars_data:
        jar_name = item['jar']
        tps = item['tps']
        
        # JAR別のパラメータを取得（なければデフォルト）
        item_l0 = item.get('l0', l0)
        item_footprint = item.get('footprint', footprint)
        item_safety = item.get('safety', safety)
        
        result = calculate_heap_size(
            tps=tps,
            p95_time=p95_time,
            footprint=item_footprint,
            l0=item_l0,
            safety=item_safety
        )
        
        concurrency = result['concurrency']
        heap_info = f"{result['heap_gb']:.2f}G ({result['heap_mb']}m)"
        
        # パラメータ表示（デフォルトと異なる場合は表示）
        l0_str = f"{int(item_l0)}" if item_l0 != l0 else "-"
        f_str = f"{item_footprint:.1f}" if item_footprint != footprint else "-"
        s_str = f"{item_safety:.1f}" if item_safety != safety else "-"
        
        row = f"| {jar_name:<12} | {tps:>8} | {l0_str:>6} | {f_str:>5} | {s_str:>4} | {concurrency:>8.1f} | {heap_info:>20} |"
        output.append(row)
    
    output.append(separator)
    output.append("")
    output.append("【凡例】L0=ベースライブセット(MB), F=フットプリント(MB/req), S=安全係数")
    output.append("【注記】'-'はデフォルト値を使用")
    output.append("")
    output.append("【算出式】")
    output.append("  N = TPS × p95[s]")
    output.append("  Heap ≈ (L0 + N × F) × Safety（256MB単位切り上げ、Xms=Xmx）")
    output.append("")
    output.append("■ Kubernetes Pod limits.memory 設計のヒント")
    output.append("")
    output.append("  上記はヒープサイズ（-Xms/-Xmx）のみの算出結果です。")
    output.append("  コンテナの limits.memory には、ヒープ以外の領域も考慮が必要です：")
    output.append("")
    output.append("  【推奨設計式】")
    output.append("    Pod limits.memory ≥ ヒープサイズ × 1.20〜1.35")
    output.append("    または")
    output.append("    Pod limits.memory ≥ ヒープサイズ + 300〜600MB")
    output.append("")
    output.append("  【具体例】")
    output.append("    ヒープ 1G (1024m)   → Pod limits: 1.5Gi 程度")
    output.append("    ヒープ 1.25G (1280m) → Pod limits: 1.75Gi 程度")
    output.append("    ヒープ 2G (2048m)    → Pod limits: 2.75Gi 程度")
    output.append("")
    output.append("  ※ Metaspace, CodeCache, スレッドスタック, Direct Buffer 等が追加で必要")
    output.append("  ※ 詳細は README.md の「コンテナ上の総メモリ設計」を参照")
    output.append("=" * 95)
    
    return "\n".join(output)


def read_csv(filename):
    """
    CSVファイルを読み込む
    
    必須列: jar, tps
    オプション列: l0_mb, f_mb_per_req, safety
    """
    import csv
    jars = []
    errors = []
    
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            # 必須列のチェック
            if 'jar' not in reader.fieldnames or 'tps' not in reader.fieldnames:
                print(f"エラー: CSVファイルに必須列（jar, tps）が含まれていません", file=sys.stderr)
                print(f"検出された列: {reader.fieldnames}", file=sys.stderr)
                sys.exit(1)
            
            for row_num, row in enumerate(reader, start=2):  # ヘッダー行を1行目とし、データは2行目から
                try:
                    # jar名の検証
                    if not row['jar'] or not row['jar'].strip():
                        errors.append(f"  行{row_num}: jar名が空です")
                        continue
                    
                    # TPSの検証
                    try:
                        tps = float(row['tps'])
                        if tps <= 0:
                            errors.append(f"  行{row_num} ({row['jar']}): TPSは正の数でなければなりません（値: {tps}）")
                            continue
                    except ValueError:
                        errors.append(f"  行{row_num} ({row['jar']}): TPSが数値ではありません（値: '{row['tps']}'）")
                        continue
                    
                    jar_data = {
                        'jar': row['jar'].strip(),
                        'tps': tps
                    }
                    
                    # オプション列があれば追加（バリデーション付き）
                    if 'l0_mb' in row and row['l0_mb']:
                        try:
                            l0_value = float(row['l0_mb'])
                            if l0_value <= 0:
                                errors.append(f"  行{row_num} ({row['jar']}): L0は正の数でなければなりません（値: {l0_value}）")
                                continue
                            jar_data['l0'] = l0_value
                        except ValueError:
                            errors.append(f"  行{row_num} ({row['jar']}): L0が数値ではありません（値: '{row['l0_mb']}'）")
                            continue
                    
                    if 'f_mb_per_req' in row and row['f_mb_per_req']:
                        try:
                            f_value = float(row['f_mb_per_req'])
                            if f_value <= 0:
                                errors.append(f"  行{row_num} ({row['jar']}): フットプリントは正の数でなければなりません（値: {f_value}）")
                                continue
                            jar_data['footprint'] = f_value
                        except ValueError:
                            errors.append(f"  行{row_num} ({row['jar']}): フットプリントが数値ではありません（値: '{row['f_mb_per_req']}'）")
                            continue
                    
                    if 'safety' in row and row['safety']:
                        try:
                            safety_value = float(row['safety'])
                            if safety_value <= 0:
                                errors.append(f"  行{row_num} ({row['jar']}): 安全係数は正の数でなければなりません（値: {safety_value}）")
                                continue
                            jar_data['safety'] = safety_value
                        except ValueError:
                            errors.append(f"  行{row_num} ({row['jar']}): 安全係数が数値ではありません（値: '{row['safety']}'）")
                            continue
                    
                    jars.append(jar_data)
                    
                except Exception as e:
                    errors.append(f"  行{row_num}: 予期しないエラー: {e}")
        
        # エラーがあれば表示して終了
        if errors:
            print(f"エラー: CSVファイルに{len(errors)}件のバリデーションエラーがあります:", file=sys.stderr)
            for error in errors:
                print(error, file=sys.stderr)
            sys.exit(1)
        
        # データが1件もない場合
        if not jars:
            print("エラー: CSVファイルに有効なデータがありません", file=sys.stderr)
            sys.exit(1)
            
    except FileNotFoundError:
        print(f"エラー: ファイルが見つかりません: {filename}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"エラー: CSVファイルの読み込みに失敗しました: {e}", file=sys.stderr)
        sys.exit(1)
    
    return jars


def list_profiles():
    """
    利用可能なプロファイル一覧を表示
    """
    print("=" * 80)
    print("利用可能なプロファイル")
    print("=" * 80)
    print("")
    for key, profile in PROFILES.items():
        print(f"【{key}】{profile['name']}")
        print(f"  L0={profile['l0']}MB, F={profile['footprint']}MB, Safety={profile['safety']}")
        print(f"  {profile['description']}")
        print("")
    print("=" * 80)


def main():
    """
    メイン処理
    """
    parser = argparse.ArgumentParser(
        description='複数のJARファイルに対してヒープサイズを一括算出',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用例:
  %(prog)s                          # デフォルトのJARリストで計算
  %(prog)s jars.csv                 # CSVファイルから読み込み
  %(prog)s --profile large          # プロファイル指定
  %(prog)s --list-profiles          # プロファイル一覧表示
  %(prog)s --p95 0.15 --safety 2.5  # 個別パラメータ指定

CSVファイル形式（基本）:
  jar,tps
  sla001.jar,368
  nml002.jar,146

CSVファイル形式（JAR別パラメータ指定）:
  jar,tps,l0_mb,f_mb_per_req,safety
  sla001.jar,368,800,4.0,2.5
  nml002.jar,146,,,         # デフォルト値を使用
  nml001.jar,100,600,3.0,   # L0とFのみ指定
        """
    )
    
    parser.add_argument(
        'csv_file',
        nargs='?',
        help='CSVファイル（jar,tps[,l0_mb,f_mb_per_req,safety]形式）'
    )
    parser.add_argument(
        '--profile',
        choices=PROFILES.keys(),
        help='プロファイルを指定（default/large/conservative/light）'
    )
    parser.add_argument(
        '--list-profiles',
        action='store_true',
        help='利用可能なプロファイル一覧を表示'
    )
    parser.add_argument(
        '--p95',
        type=float,
        help=f'p95サービス時間（秒）[デフォルト: {DEFAULT_P95_TIME}]'
    )
    parser.add_argument(
        '--footprint',
        type=float,
        help=f'1リクエスト当たりの実効フットプリント（MB）[デフォルト: {DEFAULT_FOOTPRINT}]'
    )
    parser.add_argument(
        '--l0',
        type=float,
        help=f'ベースの常駐ライブセット（MB）[デフォルト: {DEFAULT_L0}]'
    )
    parser.add_argument(
        '--safety',
        type=float,
        help=f'安全係数[デフォルト: {DEFAULT_SAFETY}]'
    )
    
    args = parser.parse_args()
    
    # プロファイル一覧表示
    if args.list_profiles:
        list_profiles()
        return
    
    # パラメータの決定（優先順位: コマンドライン引数 > プロファイル > デフォルト）
    if args.profile:
        profile = PROFILES[args.profile]
        p95_time = args.p95 if args.p95 is not None else DEFAULT_P95_TIME
        footprint = args.footprint if args.footprint is not None else profile['footprint']
        l0 = args.l0 if args.l0 is not None else profile['l0']
        safety = args.safety if args.safety is not None else profile['safety']
        profile_name = profile['name']
    else:
        p95_time = args.p95 if args.p95 is not None else DEFAULT_P95_TIME
        footprint = args.footprint if args.footprint is not None else DEFAULT_FOOTPRINT
        l0 = args.l0 if args.l0 is not None else DEFAULT_L0
        safety = args.safety if args.safety is not None else DEFAULT_SAFETY
        profile_name = None
    
    # JARリストの取得
    if args.csv_file:
        jars_data = read_csv(args.csv_file)
    else:
        jars_data = DEFAULT_JARS
    
    # 結果を出力
    output = format_table(jars_data, p95_time, footprint, l0, safety, profile_name)
    print(output)


if __name__ == '__main__':
    main()

