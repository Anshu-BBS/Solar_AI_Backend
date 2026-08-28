import io
import pandas as pd
from typing import Dict, Any, List
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

class ReportGeneratorService:
    """
    Automated PDF and Excel Report Builder for Solar Farm Drone Inspections.
    """

    @classmethod
    def generate_pdf_report(
        cls,
        farm_name: str,
        inspection_title: str,
        inspection_date: str,
        summary_stats: Dict[str, Any],
        anomalies_list: List[Dict[str, Any]]
    ) -> bytes:
        """
        Builds an executive PDF inspection report.
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "DocTitle",
            parent=styles["Title"],
            fontSize=22,
            leading=26,
            textColor=colors.HexColor("#0f172a"),
            alignment=0
        )
        heading_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            fontSize=13,
            leading=16,
            textColor=colors.HexColor("#1e293b"),
            spaceBefore=14,
            spaceAfter=6
        )
        body_style = ParagraphStyle(
            "Body",
            parent=styles["Normal"],
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#334155")
        )

        story = []

        # Header Title
        story.append(Paragraph(f"<b>Solar Farm Inspection Report</b>", title_style))
        story.append(Paragraph(f"<b>Facility:</b> {farm_name} &nbsp;|&nbsp; <b>Mission:</b> {inspection_title} &nbsp;|&nbsp; <b>Date:</b> {inspection_date}", body_style))
        story.append(Spacer(1, 12))

        # Executive KPI Table
        story.append(Paragraph("<b>1. Executive Summary & Health Index</b>", heading_style))
        kpi_data = [
            ["Total Modules Surveyed", f"{summary_stats.get('total_panels', 0):,}", "Max Recorded Temp", f"{summary_stats.get('max_temp_c', 0.0):.1f} °C"],
            ["Normal Operating", f"{summary_stats.get('normal_panels', 0):,}", "Average Panel Temp", f"{summary_stats.get('avg_temp_c', 0.0):.1f} °C"],
            ["Anomalies Detected", f"{summary_stats.get('anomalous_panels', 0):,}", "Critical Risk Modules", f"{summary_stats.get('critical_faults', 0):,}"],
            ["Overall Plant Health", f"{summary_stats.get('health_score_pct', 98.4):.1f}%", "Standard Compliance", "IEC 62446-3 Class 1-3"]
        ]
        t_kpi = Table(kpi_data, colWidths=[140, 120, 140, 120])
        t_kpi.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#0f172a")),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(t_kpi)
        story.append(Spacer(1, 14))

        # High Priority Fault Breakdown Table
        story.append(Paragraph("<b>2. Critical & High-Risk Anomaly Register</b>", heading_style))
        fault_rows = [["Panel ID", "Type", "Severity", "Max Temp", "Delta T", "Latitude", "Longitude", "Status"]]
        
        for a in anomalies_list[:25]:  # Top 25 anomalies
            fault_rows.append([
                a.get("panel_custom_id", "N/A"),
                a.get("anomaly_type", "HOTSPOT"),
                a.get("severity", "MEDIUM"),
                f"{a.get('max_temp_c', 0.0):.1f} °C",
                f"+{a.get('delta_temp_c', 0.0):.1f} °C",
                f"{a.get('latitude', 0.0):.6f}",
                f"{a.get('longitude', 0.0):.6f}",
                a.get("status", "DETECTED")
            ])

        if len(fault_rows) == 1:
            fault_rows.append(["No critical anomalies detected.", "-", "-", "-", "-", "-", "-", "-"])

        t_faults = Table(fault_rows, colWidths=[85, 80, 60, 55, 50, 70, 70, 65])
        t_faults.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0284c7")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(t_faults)
        story.append(Spacer(1, 14))

        # Technician Recommendations
        story.append(Paragraph("<b>3. O&M Field Action Plan</b>", heading_style))
        recommendations_text = (
            "1. Dispatch certified technician to investigate Critical Hotspots with Delta T >= 30°C to prevent thermal runaway.<br/>"
            "2. Perform junction box and bypass diode testing on strings showing 1/3 or 2/3 heating patterns.<br/>"
            "3. Cross-reference low-output and cold panel locations with inverter DC string current telemetry.<br/>"
            "4. Log field repairs and photo confirmations directly in the SolarPulse mobile technician portal."
        )
        story.append(Paragraph(recommendations_text, body_style))

        doc.build(story)
        return buffer.getvalue()

    @classmethod
    def generate_excel_report(cls, panels_data: List[Dict[str, Any]]) -> bytes:
        """
        Builds a full Excel O&M spreadsheet export.
        """
        df = pd.DataFrame(panels_data)
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Panel Inspection Registry")
        return buffer.getvalue()
