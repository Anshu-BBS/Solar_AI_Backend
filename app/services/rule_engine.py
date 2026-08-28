from typing import Dict, Any, Optional
from app.models.anomaly import AnomalyType, SeverityLevel

class AnomalyRuleEngine:
    """
    Explainable Rule-Based Anomaly Classifier adhering to IEC 62446-3 solar thermography standards.
    """

    @classmethod
    def evaluate_panel(
        cls,
        max_temp_c: float,
        mean_temp_c: float,
        neighbor_avg_c: float,
        delta_temp_c: float,
        hotspot_pct: float,
        ambient_temp_c: float = 32.0
    ) -> Optional[Dict[str, Any]]:
        """
        Evaluates thermal metrics and returns anomaly classification if threshold exceeded.
        """
        # Threshold: Delta T < 5.0 C is considered normal thermal variation
        if -5.0 < delta_temp_c < 5.0 and max_temp_c < (ambient_temp_c + 25.0):
            return None

        # 1. Negative Delta: Possible disconnected module or inactive string
        if delta_temp_c <= -5.0:
            return {
                "anomaly_type": AnomalyType.DISCONNECTED_MODULE,
                "severity": SeverityLevel.MEDIUM if delta_temp_c > -12.0 else SeverityLevel.HIGH,
                "confidence": 0.91,
                "rule_name": "IEC_SUB_COOLING_DISCONNECT",
                "rule_description": "Module temperature significantly below adjacent active string average, indicating open circuit or zero current flow.",
                "evidence_data": {
                    "delta_temp_c": delta_temp_c,
                    "max_temp_c": max_temp_c,
                    "neighbor_avg_c": neighbor_avg_c,
                    "criterion": "Delta T <= -5.0°C"
                }
            }

        # 2. Critical Hotspot / Extreme Overheating (IEC Class 3)
        if delta_temp_c >= 30.0 or max_temp_c >= 75.0:
            return {
                "anomaly_type": AnomalyType.HOTSPOT,
                "severity": SeverityLevel.CRITICAL,
                "confidence": 0.96,
                "rule_name": "IEC_CLASS_3_CRITICAL_OVERHEAT",
                "rule_description": "Critical localized thermal overheating (Delta T >= 30°C or T_max >= 75°C). High risk of backsheet browning or delamination.",
                "evidence_data": {
                    "delta_temp_c": delta_temp_c,
                    "max_temp_c": max_temp_c,
                    "neighbor_avg_c": neighbor_avg_c,
                    "hotspot_pct": hotspot_pct,
                    "criterion": "Delta T >= 30°C or Max Temp >= 75°C"
                }
            }

        # 3. High Severity Hotspot or Bypass Diode Anomaly (IEC Class 3)
        if delta_temp_c >= 20.0:
            anomaly_type = AnomalyType.BYPASS_DIODE if hotspot_pct > 15.0 else AnomalyType.HOTSPOT
            return {
                "anomaly_type": anomaly_type,
                "severity": SeverityLevel.HIGH,
                "confidence": 0.93,
                "rule_name": "IEC_CLASS_3_HIGH_SEVERITY",
                "rule_description": f"Severe thermal disparity detected (Delta T = {delta_temp_c:.1f}°C). Requires scheduled technician inspection.",
                "evidence_data": {
                    "delta_temp_c": delta_temp_c,
                    "max_temp_c": max_temp_c,
                    "neighbor_avg_c": neighbor_avg_c,
                    "hotspot_pct": hotspot_pct,
                    "criterion": "20.0°C <= Delta T < 30.0°C"
                }
            }

        # 4. Medium Severity Anomaly (IEC Class 2)
        if delta_temp_c >= 10.0:
            anomaly_type = AnomalyType.BYPASS_DIODE if hotspot_pct > 20.0 else AnomalyType.CELL_FAULT
            return {
                "anomaly_type": anomaly_type,
                "severity": SeverityLevel.MEDIUM,
                "confidence": 0.89,
                "rule_name": "IEC_CLASS_2_MEDIUM_SEVERITY",
                "rule_description": f"Moderate thermal anomaly (Delta T = {delta_temp_c:.1f}°C). Typical indication of internal cell crack or localized shading.",
                "evidence_data": {
                    "delta_temp_c": delta_temp_c,
                    "max_temp_c": max_temp_c,
                    "neighbor_avg_c": neighbor_avg_c,
                    "hotspot_pct": hotspot_pct,
                    "criterion": "10.0°C <= Delta T < 20.0°C"
                }
            }

        # 5. Low Severity Anomaly (IEC Class 1)
        if delta_temp_c >= 5.0:
            return {
                "anomaly_type": AnomalyType.SOILING_SHADING,
                "severity": SeverityLevel.LOW,
                "confidence": 0.84,
                "rule_name": "IEC_CLASS_1_LOW_SEVERITY",
                "rule_description": f"Minor thermal deviation (Delta T = {delta_temp_c:.1f}°C). Recommended for routine monitoring.",
                "evidence_data": {
                    "delta_temp_c": delta_temp_c,
                    "max_temp_c": max_temp_c,
                    "neighbor_avg_c": neighbor_avg_c,
                    "hotspot_pct": hotspot_pct,
                    "criterion": "5.0°C <= Delta T < 10.0°C"
                }
            }

        return None
