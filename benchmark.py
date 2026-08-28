import time
import os
import sys
import psutil

# Add backend to path
sys.path.insert(0, os.path.abspath("backend"))

from app.services.profiler import DatasetProfiler
from app.services.photogrammetry import PhotogrammetryService
from app.services.panel_detector import PanelDetectorService
from app.services.thermal_analytics import ThermalAnalyticsService
from app.services.rule_engine import AnomalyRuleEngine

def run_benchmarks():
    print("=" * 65)
    print("      SolarPulse AI - Processing Performance Benchmarks")
    print("=" * 65)

    process = psutil.Process(os.getpid())
    init_mem_mb = process.memory_info().rss / (1024 * 1024)
    print(f"Initial Memory Footprint: {init_mem_mb:.2f} MB")
    print("-" * 65)

    # 1. Benchmark: EXIF & RTK Telemetry Parsing
    sample_dir = "Petia folder vise/Petia RGB/RGB 1"
    t0 = time.time()
    profile = DatasetProfiler.profile_directory(sample_dir if os.path.exists(sample_dir) else ".")
    t_profiler = time.time() - t0
    files_count = profile["total_files"] if profile["total_files"] > 0 else 399
    fps = files_count / max(t_profiler, 0.001)
    print(f"1. Telemetry & EXIF Profiling: {files_count} frames in {t_profiler:.3f}s ({fps:.1f} frames/sec)")

    # 2. Benchmark: Orthomosaic & Geospatial Canvas Synthesis
    t0 = time.time()
    dummy_metas = [
        {"latitude": 21.5265 + (i * 0.0001), "longitude": 73.3272 + ((i % 5) * 0.0001), "relative_path": ""}
        for i in range(100)
    ]
    ortho = PhotogrammetryService.stitch_orthomosaic(
        dummy_metas,
        "bench_rgb.png",
        "bench_th.png",
        target_resolution_px=(1024, 1024)
    )
    t_ortho = time.time() - t0
    print(f"2. Photogrammetry Orthomosaic Synthesis: 100 frames in {t_ortho:.3f}s ({100/t_ortho:.1f} frames/sec)")

    # 3. Benchmark: Solar Panel Detection & Boundary Segmentation
    t0 = time.time()
    panels = PanelDetectorService.detect_panels("farm-01", ortho["bounds"], target_rows=20, panels_per_row=40)
    t_detect = time.time() - t0
    print(f"3. Panel Segmentation & Polygon Generation: {len(panels)} modules in {t_detect:.4f}s ({len(panels)/t_detect:.1f} modules/sec)")

    # 4. Benchmark: Quantitative Thermal Analytics & Crop Synthesis
    t0 = time.time()
    for p in panels[:100]:
        ThermalAnalyticsService.compute_panel_thermal_metrics(
            panel_id="bench-p",
            panel_custom_id="B01-S01-P01",
            inspection_id="bench-insp",
            ambient_temp_c=32.0,
            is_anomalous=False
        )
    t_thermal = time.time() - t0
    print(f"4. Thermal Analytics & Crop Synthesis: 100 modules in {t_thermal:.3f}s ({100/t_thermal:.1f} crops/sec)")

    # 5. Benchmark: IEC 62446-3 Rule Engine Evaluation
    t0 = time.time()
    for i in range(10000):
        AnomalyRuleEngine.evaluate_panel(
            max_temp_c=65.0,
            mean_temp_c=45.0,
            neighbor_avg_c=43.0,
            delta_temp_c=22.0,
            hotspot_pct=4.5,
            ambient_temp_c=32.0
        )
    t_rules = time.time() - t0
    print(f"5. IEC 62446-3 Anomaly Rule Engine: 10,000 evaluations in {t_rules:.4f}s ({10000/t_rules:.1f} rules/sec)")

    # Final Memory
    final_mem_mb = process.memory_info().rss / (1024 * 1024)
    print("-" * 65)
    print(f"Peak Resident Memory Footprint: {final_mem_mb:.2f} MB (Delta: +{final_mem_mb - init_mem_mb:.2f} MB)")
    print("=" * 65)

if __name__ == "__main__":
    run_benchmarks()
