# =============================================================================
# generate_ranked_list.py - Export Generator (CSV, Excel, PDF)
# Adz4Needz Lead Scoring CRM Platform
# =============================================================================

import os
import io
import json
from datetime import datetime

import pandas as pd

from config import (
    OUTPUT_DIR,
    RANKED_CSV_PATH,
    RANKED_XLSX_PATH,
    REPORT_PDF_PATH,
    COMPANY_NAME,
    COMPANY_TAGLINE,
    COMPANY_EMAIL,
    COMPANY_PHONE,
    COMPANY_WEBSITE,
)
from database import get_all_predictions, get_dashboard_stats, get_latest_model_metrics


# =============================================================================
# HELPERS
# =============================================================================

def ensure_output_dir():
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def build_export_dataframe(predictions: list) -> pd.DataFrame:
    """Convert prediction dicts to export-ready DataFrame."""
    rows = []
    for i, p in enumerate(predictions, 1):
        rows.append({
            "Rank": i,
            "Business Name": p.get("business_name", ""),
            "Business Type": p.get("business_type", ""),
            "Company Size": p.get("company_size", ""),
            "Location": p.get("location", ""),
            "Contact Person": p.get("contact_person", ""),
            "Designation": p.get("designation", ""),
            "Email": p.get("email", ""),
            "Phone": p.get("phone_number", ""),
            "WhatsApp": p.get("whatsapp_number", ""),
            "City": p.get("city", ""),
            "State": p.get("state", ""),
            "Score (%)": round(p.get("score", 0), 1),
            "Priority": p.get("priority", ""),
            "Recommendation": p.get("recommendation", ""),
            "Status": p.get("status", ""),
            "Owner": p.get("owner", ""),
            "Next Follow-up": p.get("next_followup", ""),
            "Prediction Date": p.get("prediction_date", ""),
        })
    return pd.DataFrame(rows)


# =============================================================================
# CSV EXPORT
# =============================================================================

def generate_csv(predictions: list = None) -> str:
    """Generate ranked CSV export. Returns filepath."""
    ensure_output_dir()
    if predictions is None:
        predictions = get_all_predictions()
    # Sort by score descending
    predictions = sorted(predictions, key=lambda x: x.get("score", 0), reverse=True)
    df = build_export_dataframe(predictions)
    df.to_csv(RANKED_CSV_PATH, index=False)
    print(f"[Export] CSV saved: {RANKED_CSV_PATH}")
    return RANKED_CSV_PATH


# =============================================================================
# EXCEL EXPORT
# =============================================================================

def generate_excel(predictions: list = None) -> str:
    """Generate formatted Excel report. Returns filepath."""
    ensure_output_dir()
    if predictions is None:
        predictions = get_all_predictions()
    predictions = sorted(predictions, key=lambda x: x.get("score", 0), reverse=True)
    df = build_export_dataframe(predictions)

    try:
        from openpyxl import Workbook
        from openpyxl.styles import (
            Font, PatternFill, Alignment, Border, Side,
        )
        from openpyxl.utils.dataframe import dataframe_to_rows
        from openpyxl.utils import get_column_letter

        wb = Workbook()
        ws = wb.active
        ws.title = "Ranked Leads"

        # --- Header Row ---
        header_fill = PatternFill("solid", fgColor="1565C0")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )

        for r_idx, row in enumerate(dataframe_to_rows(df, index=False, header=True)):
            ws.append(row)
            for c_idx, cell in enumerate(ws[r_idx + 1], 1):
                cell.border = thin_border
                if r_idx == 0:
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                else:
                    cell.alignment = Alignment(vertical="center")
                    # Alternate row color
                    if r_idx % 2 == 0:
                        cell.fill = PatternFill("solid", fgColor="E3F2FD")

                    # Priority color coding
                    priority_col = df.columns.get_loc("Priority") + 1
                    score_col = df.columns.get_loc("Score (%)") + 1
                    if c_idx == priority_col:
                        priority_val = row[df.columns.get_loc("Priority")]
                        if priority_val == "High":
                            cell.fill = PatternFill("solid", fgColor="C8E6C9")
                            cell.font = Font(bold=True, color="1B5E20")
                        elif priority_val == "Medium":
                            cell.fill = PatternFill("solid", fgColor="FFF9C4")
                            cell.font = Font(bold=True, color="F57F17")
                        else:
                            cell.fill = PatternFill("solid", fgColor="FFCDD2")
                            cell.font = Font(bold=True, color="B71C1C")

        # Auto-fit column widths
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))
            ws.column_dimensions[col_letter].width = min(max_len + 4, 35)

        ws.row_dimensions[1].height = 25
        ws.freeze_panes = "A2"

        # --- Summary Sheet ---
        ws2 = wb.create_sheet("Summary")
        stats = get_dashboard_stats()
        summary_data = [
            ("Report Generated", datetime.now().strftime("%d %b %Y %I:%M %p")),
            ("Company", COMPANY_NAME),
            ("Total Leads", stats.get("total_leads", 0)),
            ("High Priority", stats.get("high_priority", 0)),
            ("Medium Priority", stats.get("medium_priority", 0)),
            ("Low Priority", stats.get("low_priority", 0)),
            ("Average Score", f"{stats.get('avg_score', 0)}%"),
            ("Highest Score", f"{stats.get('highest_score', 0)}%"),
            ("Lowest Score", f"{stats.get('lowest_score', 0)}%"),
            ("Top Business Type", stats.get("top_business_type", "N/A")),
        ]
        for i, (key, val) in enumerate(summary_data, 1):
            ws2.cell(i, 1, key).font = Font(bold=True, color="1565C0")
            ws2.cell(i, 2, str(val))
        ws2.column_dimensions["A"].width = 25
        ws2.column_dimensions["B"].width = 30

        wb.save(RANKED_XLSX_PATH)
        print(f"[Export] Excel saved: {RANKED_XLSX_PATH}")
    except ImportError:
        # Fallback if openpyxl not available
        df.to_excel(RANKED_XLSX_PATH, index=False)
        print(f"[Export] Excel (basic) saved: {RANKED_XLSX_PATH}")

    return RANKED_XLSX_PATH


# =============================================================================
# PDF REPORT
# =============================================================================

def generate_pdf(predictions: list = None) -> str:
    """Generate professional PDF report. Returns filepath."""
    ensure_output_dir()
    if predictions is None:
        predictions = get_all_predictions()
    predictions = sorted(predictions, key=lambda x: x.get("score", 0), reverse=True)

    try:
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch, cm
        from reportlab.lib import colors
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle, Paragraph,
            Spacer, HRFlowable, PageBreak,
        )
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

        doc = SimpleDocTemplate(
            REPORT_PDF_PATH,
            pagesize=landscape(A4),
            rightMargin=1.5 * cm,
            leftMargin=1.5 * cm,
            topMargin=2 * cm,
            bottomMargin=2 * cm,
        )

        styles = getSampleStyleSheet()
        story = []

        # Custom styles
        title_style = ParagraphStyle(
            "Title", parent=styles["Title"],
            fontSize=22, textColor=colors.HexColor("#1565C0"),
            spaceAfter=6, alignment=TA_CENTER,
        )
        subtitle_style = ParagraphStyle(
            "Subtitle", parent=styles["Normal"],
            fontSize=12, textColor=colors.HexColor("#455A64"),
            spaceAfter=4, alignment=TA_CENTER,
        )
        section_style = ParagraphStyle(
            "Section", parent=styles["Heading2"],
            fontSize=14, textColor=colors.HexColor("#1565C0"),
            spaceBefore=12, spaceAfter=6,
        )
        normal_style = ParagraphStyle(
            "Body", parent=styles["Normal"],
            fontSize=9, textColor=colors.HexColor("#212121"),
        )
        small_style = ParagraphStyle(
            "Small", parent=styles["Normal"],
            fontSize=8, textColor=colors.HexColor("#616161"),
        )

        # --- COVER HEADER ---
        story.append(Paragraph(f"🏢 {COMPANY_NAME}", title_style))
        story.append(Paragraph(COMPANY_TAGLINE, subtitle_style))
        story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1565C0")))
        story.append(Spacer(1, 0.2 * inch))

        story.append(Paragraph("Lead Scoring & Prediction Report", section_style))
        story.append(Paragraph(
            f"Generated: {datetime.now().strftime('%A, %d %B %Y at %I:%M %p')} | "
            f"Contact: {COMPANY_EMAIL} | {COMPANY_PHONE} | {COMPANY_WEBSITE}",
            small_style,
        ))
        story.append(Spacer(1, 0.2 * inch))

        # --- SUMMARY STATS ---
        stats = get_dashboard_stats()
        story.append(Paragraph("Executive Summary", section_style))
        summary_table_data = [
            ["Metric", "Value", "Metric", "Value"],
            ["Total Leads", str(stats.get("total_leads", 0)),
             "High Priority", str(stats.get("high_priority", 0))],
            ["Average Score", f"{stats.get('avg_score', 0)}%",
             "Medium Priority", str(stats.get("medium_priority", 0))],
            ["Highest Score", f"{stats.get('highest_score', 0)}%",
             "Low Priority", str(stats.get("low_priority", 0))],
            ["Lowest Score", f"{stats.get('lowest_score', 0)}%",
             "Converted", str(stats.get("status_converted", 0))],
            ["Top Business Type", stats.get("top_business_type", "N/A"),
             "Lost", str(stats.get("status_lost", 0))],
        ]
        summary_table = Table(summary_table_data, colWidths=[3 * cm, 3 * cm, 3 * cm, 3 * cm])
        summary_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1565C0")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 10),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
            ("FONTNAME", (2, 1), (2, -1), "Helvetica-Bold"),
            ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F5F9FF")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#EDF4FF"), colors.white]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#90CAF9")),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 0.3 * inch))

        # --- PRIORITY BREAKDOWN ---
        story.append(Paragraph("Priority Distribution", section_style))
        high_pct = (stats.get("high_priority", 0) / max(stats.get("total_leads", 1), 1)) * 100
        med_pct = (stats.get("medium_priority", 0) / max(stats.get("total_leads", 1), 1)) * 100
        low_pct = (stats.get("low_priority", 0) / max(stats.get("total_leads", 1), 1)) * 100

        priority_data = [
            ["Priority", "Count", "Percentage", "Recommendation"],
            ["🔴 High Priority", str(stats.get("high_priority", 0)), f"{high_pct:.1f}%", "Call Immediately"],
            ["🟡 Medium Priority", str(stats.get("medium_priority", 0)), f"{med_pct:.1f}%", "Schedule Sales Meeting"],
            ["🔵 Low Priority", str(stats.get("low_priority", 0)), f"{low_pct:.1f}%", "Add to Nurture Campaign"],
        ]
        priority_table = Table(priority_data, colWidths=[4 * cm, 3 * cm, 3 * cm, 6 * cm])
        priority_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1565C0")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#FFEBEE")),
            ("BACKGROUND", (0, 2), (-1, 2), colors.HexColor("#FFFDE7")),
            ("BACKGROUND", (0, 3), (-1, 3), colors.HexColor("#E3F2FD")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#90CAF9")),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(priority_table)
        story.append(Spacer(1, 0.3 * inch))

        # --- TOP LEADS TABLE ---
        story.append(PageBreak())
        story.append(Paragraph("Top Ranked Leads", section_style))

        top_leads = predictions[:30]  # Show top 30 in PDF
        lead_headers = [
            "Rank", "Business Name", "Business Type", "Location",
            "Contact", "Score", "Priority", "Status", "Recommendation",
        ]
        lead_data = [lead_headers]
        for i, p in enumerate(top_leads, 1):
            score = p.get("score", 0)
            lead_data.append([
                str(i),
                str(p.get("business_name", ""))[:20],
                str(p.get("business_type", ""))[:15],
                str(p.get("location", ""))[:12],
                str(p.get("contact_person", ""))[:15],
                f"{score:.1f}%",
                str(p.get("priority", "")),
                str(p.get("status", "")),
                str(p.get("recommendation", ""))[:22],
            ])

        col_widths = [1.2 * cm, 4.5 * cm, 3.5 * cm, 3 * cm, 3.5 * cm, 1.8 * cm, 2.2 * cm, 2.5 * cm, 5 * cm]
        lead_table = Table(lead_data, colWidths=col_widths, repeatRows=1)

        lead_style = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1565C0")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 9),
            ("FONTSIZE", (0, 1), (-1, -1), 8),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#BBDEFB")),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F5F9FF"), colors.white]),
        ]
        # Color priority column
        for row_idx in range(1, len(lead_data)):
            priority = lead_data[row_idx][6]
            if priority == "High":
                lead_style.append(("TEXTCOLOR", (6, row_idx), (6, row_idx), colors.HexColor("#1B5E20")))
                lead_style.append(("FONTNAME", (6, row_idx), (6, row_idx), "Helvetica-Bold"))
            elif priority == "Medium":
                lead_style.append(("TEXTCOLOR", (6, row_idx), (6, row_idx), colors.HexColor("#E65100")))
                lead_style.append(("FONTNAME", (6, row_idx), (6, row_idx), "Helvetica-Bold"))

        lead_table.setStyle(TableStyle(lead_style))
        story.append(lead_table)
        story.append(Spacer(1, 0.3 * inch))

        # --- FOOTER ---
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#90CAF9")))
        story.append(Paragraph(
            f"Confidential Report | {COMPANY_NAME} | {COMPANY_WEBSITE} | Generated {datetime.now().strftime('%d %b %Y')}",
            ParagraphStyle("Footer", parent=styles["Normal"], fontSize=8, textColor=colors.grey, alignment=TA_CENTER),
        ))

        doc.build(story)
        print(f"[Export] PDF saved: {REPORT_PDF_PATH}")
        return REPORT_PDF_PATH

    except ImportError as e:
        print(f"[Export] ReportLab not available: {e}. PDF not generated.")
        return None
