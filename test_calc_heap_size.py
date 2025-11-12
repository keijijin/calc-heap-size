#!/usr/bin/env python3
"""
ヒープサイズ算出プログラムのユニットテスト

実行方法:
    pytest test_calc_heap_size.py
    または
    python -m pytest test_calc_heap_size.py -v
"""

import pytest
from calc_heap_size import calculate_heap_size, DEFAULT_P95_TIME, DEFAULT_FOOTPRINT, DEFAULT_L0, DEFAULT_SAFETY


class TestCalculateHeapSize:
    """ヒープサイズ算出のテストケース"""
    
    def test_default_profile_tps_368(self):
        """デフォルトプロファイル: TPS=368（高TPS）"""
        result = calculate_heap_size(tps=368)
        assert result['concurrency'] == pytest.approx(36.8, rel=1e-2)
        assert result['heap_mb'] == 1280
        assert result['heap_gb'] == pytest.approx(1.25, rel=1e-2)
        assert result['heap_jvm_arg'] == '1280m'
    
    def test_default_profile_tps_146(self):
        """デフォルトプロファイル: TPS=146（中TPS）"""
        result = calculate_heap_size(tps=146)
        assert result['concurrency'] == pytest.approx(14.6, rel=1e-2)
        assert result['heap_mb'] == 1280
        assert result['heap_gb'] == pytest.approx(1.25, rel=1e-2)
        assert result['heap_jvm_arg'] == '1280m'
    
    def test_default_profile_tps_100(self):
        """デフォルトプロファイル: TPS=100"""
        result = calculate_heap_size(tps=100)
        assert result['concurrency'] == pytest.approx(10.0, rel=1e-2)
        assert result['heap_mb'] == 1280
        assert result['heap_gb'] == pytest.approx(1.25, rel=1e-2)
        assert result['heap_jvm_arg'] == '1280m'
    
    def test_default_profile_tps_31(self):
        """デフォルトプロファイル: TPS=31（低TPS）"""
        result = calculate_heap_size(tps=31)
        assert result['concurrency'] == pytest.approx(3.1, rel=1e-2)
        assert result['heap_mb'] == 1024
        assert result['heap_gb'] == pytest.approx(1.0, rel=1e-2)
        assert result['heap_jvm_arg'] == '1G'
    
    def test_default_profile_tps_10(self):
        """デフォルトプロファイル: TPS=10（最低TPS）"""
        result = calculate_heap_size(tps=10)
        assert result['concurrency'] == pytest.approx(1.0, rel=1e-2)
        assert result['heap_mb'] == 1024
        assert result['heap_gb'] == pytest.approx(1.0, rel=1e-2)
        assert result['heap_jvm_arg'] == '1G'
    
    def test_large_profile_tps_368(self):
        """largeプロファイル: TPS=368（高TPS）"""
        result = calculate_heap_size(tps=368, l0=800, footprint=4.0)
        assert result['concurrency'] == pytest.approx(36.8, rel=1e-2)
        assert result['heap_mb'] == 2048
        assert result['heap_gb'] == pytest.approx(2.0, rel=1e-2)
        assert result['heap_jvm_arg'] == '2G'
    
    def test_large_profile_tps_146(self):
        """largeプロファイル: TPS=146（中TPS）"""
        result = calculate_heap_size(tps=146, l0=800, footprint=4.0)
        assert result['concurrency'] == pytest.approx(14.6, rel=1e-2)
        assert result['heap_mb'] == 1792
        assert result['heap_gb'] == pytest.approx(1.75, rel=1e-2)
        assert result['heap_jvm_arg'] == '1792m'
    
    def test_large_profile_tps_31(self):
        """largeプロファイル: TPS=31（低TPS）"""
        result = calculate_heap_size(tps=31, l0=800, footprint=4.0)
        assert result['concurrency'] == pytest.approx(3.1, rel=1e-2)
        assert result['heap_mb'] == 1792
        assert result['heap_gb'] == pytest.approx(1.75, rel=1e-2)
        assert result['heap_jvm_arg'] == '1792m'
    
    def test_conservative_profile_tps_368(self):
        """conservativeプロファイル: TPS=368（高TPS）"""
        result = calculate_heap_size(tps=368, l0=800, footprint=4.0, safety=2.5)
        assert result['concurrency'] == pytest.approx(36.8, rel=1e-2)
        assert result['heap_mb'] == 2560
        assert result['heap_gb'] == pytest.approx(2.5, rel=1e-2)
        assert result['heap_jvm_arg'] == '2560m'
    
    def test_light_profile_tps_368(self):
        """lightプロファイル: TPS=368（非推奨、検証用）"""
        result = calculate_heap_size(tps=368, l0=300, footprint=0.5, safety=2.0)
        assert result['concurrency'] == pytest.approx(36.8, rel=1e-2)
        assert result['heap_mb'] == 768
        assert result['heap_gb'] == pytest.approx(0.75, rel=1e-2)
        assert result['heap_jvm_arg'] == '768m'
    
    def test_light_profile_tps_31(self):
        """lightプロファイル: TPS=31（非推奨、検証用）"""
        result = calculate_heap_size(tps=31, l0=300, footprint=0.5, safety=2.0)
        assert result['concurrency'] == pytest.approx(3.1, rel=1e-2)
        assert result['heap_mb'] == 768
        assert result['heap_gb'] == pytest.approx(0.75, rel=1e-2)
        assert result['heap_jvm_arg'] == '768m'
    
    def test_custom_p95(self):
        """カスタムp95値のテスト"""
        result = calculate_heap_size(tps=100, p95_time=0.15)
        assert result['concurrency'] == pytest.approx(15.0, rel=1e-2)
        assert result['heap_mb'] == 1280
    
    def test_custom_unit_512mb(self):
        """カスタム切り上げ単位: 512MB"""
        result = calculate_heap_size(tps=100, unit=512)
        assert result['heap_mb'] % 512 == 0
        assert result['heap_mb'] == 1536
    
    def test_jvm_arg_format_mb(self):
        """JVM引数形式: MB単位"""
        result = calculate_heap_size(tps=100)
        assert result['heap_jvm_arg'] == '1280m'
    
    def test_jvm_arg_format_gb(self):
        """JVM引数形式: GB単位（1024の倍数）"""
        result = calculate_heap_size(tps=31)
        assert result['heap_jvm_arg'] == '1G'
        
        result2 = calculate_heap_size(tps=368, l0=800, footprint=4.0)
        assert result2['heap_jvm_arg'] == '2G'
    
    def test_concurrency_calculation(self):
        """並行度Nの計算テスト"""
        result = calculate_heap_size(tps=100, p95_time=0.2)
        assert result['concurrency'] == pytest.approx(20.0, rel=1e-2)
        
        result2 = calculate_heap_size(tps=50, p95_time=0.05)
        assert result2['concurrency'] == pytest.approx(2.5, rel=1e-2)
    
    def test_heap_raw_calculation(self):
        """ヒープサイズ（切り上げ前）の計算テスト"""
        # (L0 + N × F) × Safety
        result = calculate_heap_size(tps=100, p95_time=0.1, footprint=2.0, l0=500, safety=2.0)
        # N = 100 × 0.1 = 10
        # Heap_raw = (500 + 10 × 2.0) × 2.0 = (500 + 20) × 2.0 = 520 × 2.0 = 1040
        assert result['heap_raw'] == pytest.approx(1040.0, rel=1e-2)
        assert result['heap_mb'] == 1280  # 1040を256MB単位で切り上げ
    
    def test_edge_case_low_tps(self):
        """エッジケース: 非常に低いTPS"""
        result = calculate_heap_size(tps=1)
        assert result['concurrency'] == pytest.approx(0.1, rel=1e-2)
        assert result['heap_mb'] == 1024
    
    def test_edge_case_high_tps(self):
        """エッジケース: 非常に高いTPS"""
        result = calculate_heap_size(tps=1000)
        assert result['concurrency'] == pytest.approx(100.0, rel=1e-2)
        assert result['heap_mb'] == 1536
    
    def test_default_values(self):
        """デフォルト値の確認"""
        assert DEFAULT_P95_TIME == 0.1
        assert DEFAULT_FOOTPRINT == 2.0
        assert DEFAULT_L0 == 500
        assert DEFAULT_SAFETY == 2.0


class TestParameterValidation:
    """パラメータバリデーションのテストケース"""
    
    def test_positive_tps(self):
        """正のTPS値は正常に処理される"""
        result = calculate_heap_size(tps=100)
        assert result is not None
        assert result['heap_mb'] > 0
    
    def test_fractional_tps(self):
        """小数点のTPS値も正常に処理される"""
        result = calculate_heap_size(tps=99.5)
        assert result['concurrency'] == pytest.approx(9.95, rel=1e-2)
    
    def test_small_values(self):
        """非常に小さい値でも正常に処理される"""
        result = calculate_heap_size(tps=0.1, p95_time=0.01, footprint=0.1, l0=100, safety=1.5)
        assert result is not None
        assert result['heap_mb'] > 0


class TestRegressionComparison:
    """比較ドキュメント（COMPARISON.md）の期待値を検証"""
    
    def test_comparison_light_profile(self):
        """修正前（light）プロファイルの期待値"""
        # 全JARが768mに収束することを確認
        for tps in [368, 146, 100, 68, 31, 27, 10]:
            result = calculate_heap_size(tps=tps, l0=300, footprint=0.5, safety=2.0)
            assert result['heap_mb'] == 768
    
    def test_comparison_default_profile_high_tps(self):
        """修正後（default）プロファイル: 高TPS（TPS >= 68）"""
        for tps in [368, 146, 100, 68]:
            result = calculate_heap_size(tps=tps, l0=500, footprint=2.0, safety=2.0)
            assert result['heap_mb'] == 1280
    
    def test_comparison_default_profile_low_tps(self):
        """修正後（default）プロファイル: 低TPS（TPS < 68）"""
        for tps in [31, 27, 10]:
            result = calculate_heap_size(tps=tps, l0=500, footprint=2.0, safety=2.0)
            assert result['heap_mb'] == 1024
    
    def test_comparison_large_profile_368(self):
        """largeプロファイル: TPS=368 → 2048m (2G)"""
        result = calculate_heap_size(tps=368, l0=800, footprint=4.0, safety=2.0)
        assert result['heap_mb'] == 2048
    
    def test_comparison_large_profile_146(self):
        """largeプロファイル: TPS=146 → 1792m (1.75G)"""
        result = calculate_heap_size(tps=146, l0=800, footprint=4.0, safety=2.0)
        assert result['heap_mb'] == 1792
    
    def test_comparison_conservative_profile_368(self):
        """conservativeプロファイル: TPS=368 → 2560m (2.5G)"""
        result = calculate_heap_size(tps=368, l0=800, footprint=4.0, safety=2.5)
        assert result['heap_mb'] == 2560


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

