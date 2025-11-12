# ヒープサイズ算出プログラム

このプログラムは、TPS（Transactions Per Second）などのパラメータから、Java/JVMアプリケーション用の最適なヒープサイズを算出します。

## 概要

### 算出式

```
N = TPS × p95[s]
Heap ≈ (L0 + N × F) × Safety（256MB単位切り上げ）
```

- **N**: 並行度
- **TPS**: Transactions Per Second（トランザクション/秒）
- **p95**: p95サービス時間（秒）
- **L0**: ベースの常駐ライブセット（MB）
- **F**: 1リクエスト当たりの実効フットプリント（MB）
- **Safety**: 安全係数

### デフォルト値（推奨の保守的スタート）

- **p95サービス時間**: 0.1秒（100ms）
- **フットプリント**: 2.0MB（Camel+Spring Boot構成の現実的な値）
- **ベースライブセット**: 500MB（フレームワーク常駐+余白を考慮）
- **安全係数**: 2.0

> **注意**: 以前のデフォルト値（L0=300MB、F=0.5MB）は実運用には軽すぎるため、Camel/Spring Boot環境で現実的な値に変更しました。
> JSONの変換、ヘッダ/Exchange、バッファ、G1の余白を考慮すると、L0は500〜800MB、Fは1.5〜4MBが妥当です。

## ファイル構成

- `calc_heap_size.py`: 単一のTPSに対してヒープサイズを算出
- `batch_calc.py`: 複数のJARファイルに対して一括算出（プロファイル機能付き）
- `jars.csv`: 基本的なJARリスト（jar, tps）
- `jars_advanced.csv`: JAR別パラメータ指定のサンプル（jar, tps, l0_mb, f_mb_per_req, safety）
- `description.txt`: 仕様書・設計ドキュメント

## 使用方法

### 1. 単一のTPS値で算出

```bash
# 基本的な使い方
python calc_heap_size.py 368

# 詳細なオプション指定
python calc_heap_size.py --tps 100 --p95 0.15 --footprint 0.6

# バッチモード（結果のみ出力）
python calc_heap_size.py 368 --batch
```

#### オプション

- `tps`: TPS値（必須）
- `--p95`: p95サービス時間（秒）[デフォルト: 0.1]
- `--footprint`: フットプリント（MB）[デフォルト: 2.0]
- `--l0`: ベースライブセット（MB）[デフォルト: 500]
- `--safety`: 安全係数 [デフォルト: 2.0]
- `--batch`: バッチモード（結果のみ出力）

#### 出力例

```
============================================================
ヒープサイズ算出結果
============================================================

■ 入力パラメータ
  TPS（Transactions Per Second）:     368.00
  p95サービス時間（秒）        :       0.10
  フットプリント（MB/req）     :       2.00
  ベースライブセット L0（MB）  :     500.00
  安全係数（Safety）           :       2.00

■ 算出結果
  並行度 N = TPS × p95         :      36.80
  ヒープ概算（切り上げ前）     :    1073.60 MB
  ヒープサイズ（256MB単位）    :       1280 MB
                               :       1.25 GB

■ JVM引数（Xms=Xmx）
  -Xms1280m -Xmx1280m

============================================================

【算出式】
  N = TPS × p95[s]
  Heap ≈ (L0 + N × F) × Safety（256MB単位切り上げ）
============================================================
```

### 2. 複数のJARファイルに対して一括算出

```bash
# デフォルトのJARリストで算出（推奨の保守的スタート）
python batch_calc.py

# プロファイル一覧を表示
python batch_calc.py --list-profiles

# プロファイルを指定して算出
python batch_calc.py --profile large          # 大きめペイロード向け
python batch_calc.py --profile conservative   # 最も保守的

# CSVファイルから読み込んで算出
python batch_calc.py jars.csv

# JAR別のパラメータを指定したCSVで算出
python batch_calc.py jars_advanced.csv

# パラメータを個別に変更して算出
python batch_calc.py --p95 0.15 --safety 2.5
```

#### プロファイル

| プロファイル | L0 (MB) | F (MB) | Safety | 用途 |
|------------|---------|--------|--------|------|
| default    | 500     | 2.0    | 2.0    | 推奨の保守的スタート |
| large      | 800     | 4.0    | 2.0    | 大きめペイロード／ルート多め |
| conservative | 800   | 4.0    | 2.5    | 最も保守的（ピーキーな負荷） |
| light      | 300     | 0.5    | 2.0    | 軽量構成（非推奨、検証用のみ） |

#### CSVファイル形式

##### 基本形式（jar, tps）

```csv
jar,tps
app001.jar,368
app002.jar,146
app003.jar,100
app004.jar,31
```

##### JAR別パラメータ指定（jar, tps, l0_mb, f_mb_per_req, safety）

```csv
jar,tps,l0_mb,f_mb_per_req,safety
app001.jar,368,800,4.0,2.5
app002.jar,146,,,
app003.jar,100,600,3.0,
app004.jar,31,,,
```

- 空欄の場合はデフォルト値（またはプロファイルの値）を使用
- 高TPS、大きめペイロード、複雑な変換処理のJARのみ個別設定を推奨

#### 出力例（デフォルトプロファイル）

```
===============================================================================================
ヒープサイズ一括算出結果
===============================================================================================

■ 共通パラメータ（デフォルト値、JAR別設定で上書き可能）
  p95サービス時間（秒）        : 0.1
  フットプリント（MB/req）     : 2.0
  ベースライブセット L0（MB）  : 500
  安全係数（Safety）           : 2.0

■ 算出結果

|--------------|----------|--------|------|------|----------|----------------------|
| JAR          |  TPS/台 |     L0 |    F |    S |   並行度N |        ヒープサイズ |
|--------------|----------|--------|------|------|----------|----------------------|
| app001.jar   |      368 |      - |    - |    - |     36.8 |        1.25G (1280m) |
| app002.jar   |      146 |      - |    - |    - |     14.6 |        1.25G (1280m) |
| app003.jar   |      100 |      - |    - |    - |     10.0 |        1.25G (1280m) |
| app004.jar   |       68 |      - |    - |    - |      6.8 |        1.25G (1280m) |
| app005.jar   |       31 |      - |    - |    - |      3.1 |           1G (1024m) |
| app006.jar   |       27 |      - |    - |    - |      2.7 |           1G (1024m) |
| app007.jar   |       10 |      - |    - |    - |      1.0 |           1G (1024m) |
| app008.jar   |       10 |      - |    - |    - |      1.0 |           1G (1024m) |
| app009.jar   |       10 |      - |    - |    - |      1.0 |           1G (1024m) |
|--------------|----------|--------|------|------|----------|----------------------|

【凡例】L0=ベースライブセット(MB), F=フットプリント(MB/req), S=安全係数
【注記】'-'はデフォルト値を使用

【算出式】
  N = TPS × p95[s]
  Heap ≈ (L0 + N × F) × Safety（256MB単位切り上げ、Xms=Xmx）
===============================================================================================
```

#### 出力例（largeプロファイル）

```bash
python batch_calc.py --profile large
```

高TPS（app001: 368）→ **2G**、中TPS（app002: 146）→ **1.75G**、低TPS（≤31）→ **1.75G** と、より余裕のある初期値が算出されます。

## 実運用に向けた推奨設定

### 重要：コンテナ上の総メモリ設計

本ツールで算出されるのは**ヒープサイズ（-Xms/-Xmx）のみ**です。  
実際の Kubernetes Pod や Docker コンテナの **limits.memory** には、ヒープ以外のメモリ領域も考慮する必要があります。

#### コンテナメモリの内訳

```
Pod/Container総メモリ = ヒープ + ネイティブ領域
```

**ネイティブ領域の内訳**:
- **Metaspace**: クラスメタデータ（通常 100〜256MB）
- **CodeCache**: JITコンパイル済みコード（通常 50〜128MB）
- **スレッドスタック**: スレッド数 × スタックサイズ（例: 100スレッド × 1MB = 100MB）
- **Direct Buffer**: NIO や Netty 等で使用（通常 50〜200MB）
- **JIT/NMT**: その他のネイティブメモリ（通常 50〜100MB）

#### 推奨設計式

```
Pod limits.memory ≥ ヒープサイズ × 1.20〜1.35
または
Pod limits.memory ≥ ヒープサイズ + 300〜600MB
```

#### 具体例

| ツール算出ヒープ | ネイティブ領域（目安） | Pod limits.memory（推奨） |
|-----------------|---------------------|-------------------------|
| 1024m (1G)      | 300MB               | 1.5Gi (1536MiB) 程度     |
| 1280m (1.25G)   | 350MB               | 1.75Gi (1792MiB) 程度    |
| 2048m (2G)      | 500MB               | 2.75Gi (2816MiB) 程度    |

**注意**: HawtIO や監視ツールを有効化すると、さらに 50〜100MB 追加で必要になる場合があります。

### JVM/GC設定（JDK17 + G1想定）

```bash
# 基本設定
-Xms${HEAP_SIZE} -Xmx${HEAP_SIZE}
-XX:+UseG1GC
-XX:MaxGCPauseMillis=200
-XX:+AlwaysPreTouch

# GCログ（詳細）
-Xlog:gc*:file=logs/gc.log:time,uptime,level,tags:filecount=5,filesize=10M

# Metaspace設定（必要に応じて調整）
-XX:MetaspaceSize=128m -XX:MaxMetaspaceSize=256m

# CodeCache設定（必要に応じて調整）
-XX:ReservedCodeCacheSize=128m

# OOMエラー時のヒープダンプ
-XX:+HeapDumpOnOutOfMemoryError
-XX:HeapDumpPath=logs/heapdump.hprof
```

**推奨JVMオプション解説**:
- `-XX:+AlwaysPreTouch`: 起動時に全ヒープをタッチし、初回GCの遅延を回避
- `-XX:MaxGCPauseMillis=200`: GC停止時間の目標（ms）。低レイテンシ重視なら 100〜150ms に設定
- `filecount=5,filesize=10M`: GCログのローテーション設定

### Camel StreamCache設定（OOM回避）

```properties
camel.springboot.stream-caching-spool-enabled=true
camel.springboot.stream-caching-spool-threshold=2097152
# スプール閾値（バイト）: 2MB以上のペイロードをディスクにスプール
camel.springboot.stream-caching-spool-directory=/tmp/camel-spool
```

### 監視と観測ポイント

#### 1. GCログの確認項目

- **Young/Old比率**: Old領域の使用率が 70% 超で警戒、90% 超で危険
- **昇格（Promotion）**: 頻繁な昇格はヒープ不足の兆候
- **STW時間合計**: 全体時間の 5% 以下が理想、10% 超は改善必要

#### 2. HawtIO/JMX メトリクス

- **inflight exchanges**: 実並行度N（想定値と乖離がないか確認）
- **blocked exchanges**: ブロックされている Exchange（0が理想）
- **heap usage**: ヒープ使用率（Old領域に注目）

#### 3. Micrometer メトリクス（推奨セット）

**必須メトリクス**:
- `CamelExchangesTotal`: 総 Exchange 数（成功/失敗を分離）
- `CamelExchangesFailed`: 失敗した Exchange 数
- `CamelInflightExchanges`: 実行中の Exchange 数（リアルタイム並行度N）
  - **注意**: Camel 4 では Micrometer 名称が整理されているため、メトリクス名を確認
- Route latency の **p95/p99**: サービス時間のパーセンタイル

**推奨追加メトリクス**:
- JVM メモリ使用量（`jvm.memory.used`, `jvm.memory.max`）
- GC 回数/時間（`jvm.gc.pause`）
- スレッドプール状況（`executor.*`）

## パラメータの決定方法（実測ベース）

### 重要：p95の定義と測定境界

**p95サービス時間**は、以下のように定義します：

- **測定範囲**: リクエスト受信からレスポンス返却までのアプリケーション境界全体
- **注意点**: 外部APIやSaaS呼び出しを含む場合、待機時間も含まれる
  - 外部I/O待機が長い場合は、**アプリ内処理時間**と**外部待機を含む全体時間**を分けて記録
  - 外部I/O多用の場合は `conservative` プロファイル推奨
- **取得方法**: Micrometer の `CamelMessageHistory` や `route latency` メトリクスから取得
  - Camel 4 以降は Micrometer 名称が整理されているため、メトリクス名を確認すること

### 1. L0（ベースライブセット）の実測

```bash
# アプリ起動後、軽負荷（10〜20 TPS）で5分間実行
# GCログまたはJMXで "Used heap" の安定値を確認
# 目安: 500〜800MB（フレームワーク常駐分）

# GCログでの確認例（G1GC）:
# [gc,heap] GC(10) Eden regions: 120->0(120) ... Heap: 480M(1024M)->420M(1024M)
# → Old領域の安定値がL0の目安
```

### 2. F（フットプリント）のキャリブレーション

```bash
# 目標TPSで5分負荷をかけ、平均inflight（実測N）とOld領域増分から逆算
# 近似式: F ≈ (Old安定値 - L0) / N (MB/req)
# JSONが重い／POJOが深い／ヘッダ多い → Fは増加

# 実測手順:
# 1. 一定RPS（目標TPS相当）で負荷をかけてsteadyにする
# 2. Micrometerで「inflightの最大値」を確認 → これが実測N
# 3. GCログまたはヒープダンプで「Old gen増分」を確認
# 4. F = (Old gen増分) / (実測N) として逆算
# 5. ±256〜512MBで微調整し、GCログで確認
```

### 3. 実測に基づく再推定の推奨手順（重要）

本ツールの初期値は保守的スタートとして優秀ですが、**本番想定では以下の手順で再推定を推奨**します：

1. **初期値算出**: 本ツールでヒープサイズ初期値を算出（`default` プロファイル推奨）
2. **短時間負荷試験**（5〜10分）:
   - 目標TPSで負荷をかける
   - Micrometerで「inflight最大値」と「p95（秒）」を実測
   - GCログで「Old gen安定値」と「GC頻度/STW時間」を確認
3. **パラメータ再推定**:
   - L0 = Old gen の軽負荷時安定値（500〜800MB）
   - F = (Old gen増分) / (実測inflight最大値)
4. **微調整**:
   - Old逼迫/昇格多い → **+256〜512MB** 増量
   - 余裕大&GC回数少なすぎ → **-256MB** 減量
5. **監視体制**: Micrometer メトリクスを継続監視
   - `CamelExchangesTotal`, `CamelExchangesFailed`
   - `CamelInflightExchanges` (Camel 4では名称変更に注意)
   - Route latency の p95/p99

### 4. プロファイル選択の目安

| 条件 | 推奨プロファイル | 結果目安 |
|-----|----------------|---------|
| 標準的なREST/JSON、スプール有効 | `default` | 1G〜1.25G |
| 大容量メッセージ、複雑な変換、ルート多数 | `large` | 1.5G〜2G |
| ピーキーな負荷、未知のアプリ | `conservative` | 2G〜2.5G |
| 検証用（非推奨） | `light` | 768m〜1G |

### 5. 調整フロー

1. 算出した初期値で Xms=Xmx 固定 → スプール有効化
2. 目標RPS/TPSで10〜15分負荷試験
3. p95が目標内＆GC安定（STW<5%かつYoung中心）→据え置き
4. Old逼迫/昇格多い→**+256〜512MB**増量
5. 余裕大＆GC回数少なすぎ→**-256MB**減量
6. inflightが想定Nより大きい場合はアプリ遅延を疑い、N再算定
