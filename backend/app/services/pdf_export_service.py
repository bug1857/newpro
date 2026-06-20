import os
from datetime import datetime, timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas
from typing import Dict, Any

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            super().showPage()
        super().save()

    def draw_page_number(self, page_count):
        # Skip header and footer on the cover page (Page 1)
        if self._pageNumber == 1:
            return
        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor('#4B5563'))
        
        # Header text and thin rule
        self.drawString(54, 750, "SustainOCPM — Business Responsibility & Sustainability Reporting (BRSR)")
        self.setStrokeColor(colors.HexColor('#E5E7EB'))
        self.setLineWidth(0.5)
        self.line(54, 742, 558, 742)
        
        # Footer text and page count
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor('#9CA3AF'))
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 35, page_text)
        
        now_str = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
        self.drawString(54, 35, f"Report Generated: {now_str} | Confidential Audit Document")
        self.line(54, 47, 558, 47)
        self.restoreState()

class PDFExportService:
    @staticmethod
    def generate_pdf(report: Dict[str, Any], output_path: str) -> str:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Page size Letter: 612 x 792 pt. Margins: 0.75in (54pt)
        # Printable width: 612 - 108 = 504 pt.
        doc = SimpleDocTemplate(
            output_path,
            pagesize=letter,
            leftMargin=54,
            rightMargin=54,
            topMargin=72,
            bottomMargin=72
        )
        
        styles = getSampleStyleSheet()
        
        # Custom styles using Hex Colors
        title_style = ParagraphStyle(
            'CoverTitle',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=28,
            leading=34,
            textColor=colors.HexColor('#1E3A8A'),
            spaceAfter=15
        )
        
        subtitle_style = ParagraphStyle(
            'CoverSubtitle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=14,
            leading=18,
            textColor=colors.HexColor('#4B5563'),
            spaceAfter=40
        )
        
        h1_style = ParagraphStyle(
            'SectionH1',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=18,
            leading=22,
            textColor=colors.HexColor('#1E3A8A'),
            spaceBefore=15,
            spaceAfter=10,
            keepWithNext=True
        )

        h2_style = ParagraphStyle(
            'SectionH2',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=16,
            textColor=colors.HexColor('#2563EB'),
            spaceBefore=10,
            spaceAfter=6,
            keepWithNext=True
        )

        body_style = ParagraphStyle(
            'BodyCharcoal',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#374151'),
            spaceAfter=8
        )
        
        meta_label_style = ParagraphStyle(
            'MetaLabel',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#4B5563')
        )
        
        meta_val_style = ParagraphStyle(
            'MetaValue',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#111827')
        )

        table_header_style = ParagraphStyle(
            'TableHeader',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=9,
            leading=12,
            textColor=colors.white
        )

        table_body_style = ParagraphStyle(
            'TableBody',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=8,
            leading=11,
            textColor=colors.HexColor('#374151')
        )

        table_body_bold_style = ParagraphStyle(
            'TableBodyBold',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=8,
            leading=11,
            textColor=colors.HexColor('#111827')
        )

        story = []
        
        # ------------------ COVER PAGE ------------------
        story.append(Spacer(1, 100))
        story.append(Paragraph("SustainOCPM Compliance Report", title_style))
        story.append(Paragraph("Business Responsibility and Sustainability Reporting (BRSR) Disclosures", subtitle_style))
        
        # Draw decorative rule
        story.append(Table([[""]], colWidths=[504], rowHeights=[4], style=TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#2563EB')),
            ('BOTTOMPADDING', (0,0), (-1,-1), 0),
            ('TOPPADDING', (0,0), (-1,-1), 0),
        ])))
        story.append(Spacer(1, 40))
        
        # Cover metadata box
        sec_a = report.get("section_a", {})
        meta_data = [
            [Paragraph("Organization Name:", meta_label_style), Paragraph(str(sec_a.get("organization_name", "N/A")), meta_val_style)],
            [Paragraph("Workspace context:", meta_label_style), Paragraph(str(sec_a.get("workspace_name", "N/A")), meta_val_style)],
            [Paragraph("Project Context:", meta_label_style), Paragraph(str(sec_a.get("project_name", "N/A")), meta_val_style)],
            [Paragraph("Reporting Period:", meta_label_style), Paragraph(str(sec_a.get("reporting_period", "N/A")), meta_val_style)],
            [Paragraph("Report Version:", meta_label_style), Paragraph(f"Version {report.get('report_version', 1)}", meta_val_style)],
            [Paragraph("Audit Readiness:", meta_label_style), Paragraph(str(report.get("audit_readiness", "N/A")), meta_val_style)],
            [Paragraph("Report SHA256 Hash:", meta_label_style), Paragraph(str(report.get("sha256_hash", "N/A")), ParagraphStyle('Mono', parent=meta_val_style, fontName='Courier', fontSize=7))],
        ]
        meta_table = Table(meta_data, colWidths=[150, 354])
        meta_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('LINEBELOW', (0,0), (-1,-1), 0.5, colors.HexColor('#F3F4F6')),
        ]))
        story.append(meta_table)
        
        story.append(PageBreak())
        
        # ------------------ EXECUTIVE OVERVIEW ------------------
        story.append(Paragraph("Executive Summary", h1_style))
        exec_summary = report.get("executive_summary", "Summary not generated.")
        story.append(Paragraph(exec_summary, body_style))
        story.append(Spacer(1, 15))
        
        story.append(Paragraph("Key Compliance & Sustainability KPIs", h2_style))
        sec_b = report.get("section_b", {})
        sec_c = report.get("section_c", {})
        
        kpi_data = [
            [
                Paragraph("Process Compliance Score", table_header_style),
                Paragraph("Carbon Fitness Score", table_header_style),
                Paragraph("ESG Overall Score", table_header_style),
                Paragraph("Total Actual Emissions", table_header_style)
            ],
            [
                Paragraph(f"{sec_b.get('compliance_score', 0.0) * 100:.1f}%", table_body_bold_style),
                Paragraph(f"{sec_b.get('carbon_fitness', 0.0) * 100:.1f}%", table_body_bold_style),
                Paragraph(f"{sec_c.get('esg_overall_score', 0.0) * 100:.1f}%", table_body_bold_style),
                Paragraph(f"{sec_c.get('total_actual_emissions_kg', 0.0):,.1f} kg", table_body_bold_style)
            ]
        ]
        kpi_table = Table(kpi_data, colWidths=[126, 126, 126, 126])
        kpi_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1E3A8A')),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
            ('TOPPADDING', (0,0), (-1,-1), 8),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
        ]))
        story.append(kpi_table)
        story.append(Spacer(1, 20))

        # ------------------ SECTION A: GENERAL DISCLOSURES ------------------
        story.append(Paragraph("Section A: General Disclosures", h1_style))
        story.append(Paragraph("This section outlines basic details of the reporting organization and scope boundary.", body_style))
        story.append(meta_table)
        story.append(Spacer(1, 20))

        # ------------------ SECTION B: MANAGEMENT & PROCESS DISCLOSURES ------------------
        story.append(Paragraph("Section B: Process & Management Disclosures", h1_style))
        story.append(Paragraph(f"<b>Conformance Check Methodology:</b> {sec_b.get('conformance_method', 'N/A')}", body_style))
        story.append(Paragraph(f"<b>Total Evaluated Traces:</b> {sec_b.get('total_trace_count', 0):,}", body_style))
        story.append(Paragraph(f"<b>Non-Conforming Traces:</b> {sec_b.get('non_conforming_trace_count', 0):,}", body_style))
        
        # Bottlenecks Table
        bots = sec_b.get("bottlenecks", [])
        if bots:
            story.append(Paragraph("Significant Bottlenecks Impacting Wait Times", h2_style))
            bot_rows = [[
                Paragraph("Activity Name", table_header_style),
                Paragraph("Average Wait Time (sec)", table_header_style),
                Paragraph("Occurrences", table_header_style)
            ]]
            for b in bots:
                bot_rows.append([
                    Paragraph(b.get("activity_name", ""), table_body_style),
                    Paragraph(f"{b.get('average_wait_time_sec', 0.0):,.1f}", table_body_style),
                    Paragraph(str(b.get('occurrence_count', 0)), table_body_style)
                ])
            bot_table = Table(bot_rows, colWidths=[250, 130, 124])
            bot_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2563EB')),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('BOTTOMPADDING', (0,0), (-1,-1), 6),
                ('TOPPADDING', (0,0), (-1,-1), 6),
                ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E5E7EB')),
            ]))
            story.append(bot_table)
            story.append(Spacer(1, 15))

        # ------------------ SECTION C: PRINCIPLE-WISE PERFORMANCE ------------------
        story.append(Paragraph("Section C: Principle-wise Performance Disclosures", h1_style))
        story.append(Paragraph("<b>Resource Draw & Footprint Mappings:</b>", h2_style))
        res_data = [
            [Paragraph("Energy Consumption (kWh)", meta_label_style), Paragraph(f"{sec_c.get('total_energy_consumption_kwh', 0.0):,.1f} kWh", meta_val_style)],
            [Paragraph("Water Consumption (Liters)", meta_label_style), Paragraph(f"{sec_c.get('total_water_consumption_liters', 0.0):,.1f} L", meta_val_style)],
            [Paragraph("Waste Generated (kg)", meta_label_style), Paragraph(f"{sec_c.get('total_waste_generation_kg', 0.0):,.1f} kg", meta_val_style)],
            [Paragraph("Carbon Budget Limit", meta_label_style), Paragraph(f"{sec_c.get('carbon_budget_limit_kg', 0.0):,.1f} kg CO2e", meta_val_style)],
            [Paragraph("Carbon Budget Status", meta_label_style), Paragraph("EXCEEDED" if sec_c.get("carbon_budget_exceeded") else "CONFORMING", ParagraphStyle('Status', parent=meta_val_style, textColor=colors.HexColor('#DC2626') if sec_c.get("carbon_budget_exceeded") else colors.HexColor('#16A34A')))],
        ]
        res_table = Table(res_data, colWidths=[200, 304])
        res_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('LINEBELOW', (0,0), (-1,-1), 0.5, colors.HexColor('#F3F4F6')),
        ]))
        story.append(res_table)
        story.append(Spacer(1, 15))

        # Carbon Hotspots
        hotspots = sec_c.get("carbon_hotspots", [])
        if hotspots:
            story.append(Paragraph("High-Impact Carbon Hotspots", h2_style))
            hot_rows = [[
                Paragraph("Activity Name", table_header_style),
                Paragraph("Emissions (kg CO2e)", table_header_style),
                Paragraph("Contribution (%)", table_header_style)
            ]]
            for h in hotspots:
                hot_rows.append([
                    Paragraph(h.get("activity_name", ""), table_body_style),
                    Paragraph(f"{h.get('emissions_kg', 0.0):,.1f}", table_body_style),
                    Paragraph(f"{h.get('contribution_percentage', 0.0):.1f}%", table_body_style)
                ])
            hot_table = Table(hot_rows, colWidths=[250, 130, 124])
            hot_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2563EB')),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('BOTTOMPADDING', (0,0), (-1,-1), 6),
                ('TOPPADDING', (0,0), (-1,-1), 6),
                ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E5E7EB')),
            ]))
            story.append(hot_table)
            story.append(Spacer(1, 15))

        # ------------------ SECTION D: TRACEABILITY MATRIX ------------------
        story.append(Paragraph("Section D: Traceability Matrix", h1_style))
        trace = report.get("section_d", {}).get("traceability_matrix", [])
        if trace:
            trace_rows = [[
                Paragraph("BRSR Metric", table_header_style),
                Paragraph("Originating Engine", table_header_style),
                Paragraph("Database Table / Source", table_header_style),
                Paragraph("Reference Field", table_header_style)
            ]]
            for t in trace:
                trace_rows.append([
                    Paragraph(t.get("brsr_metric", ""), table_body_bold_style),
                    Paragraph(t.get("source_engine", ""), table_body_style),
                    Paragraph(t.get("database_source", ""), table_body_style),
                    Paragraph(t.get("reference_field", ""), table_body_style)
                ])
            trace_table = Table(trace_rows, colWidths=[120, 120, 150, 114])
            trace_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1E3A8A')),
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('BOTTOMPADDING', (0,0), (-1,-1), 6),
                ('TOPPADDING', (0,0), (-1,-1), 6),
                ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#E5E7EB')),
            ]))
            story.append(trace_table)
            story.append(Spacer(1, 15))

        # ------------------ AI RECOMMENDATIONS ------------------
        recs = report.get("recommendations", [])
        if recs:
            story.append(PageBreak())
            story.append(Paragraph("Compliance & Sustainability Recommendations", h1_style))
            story.append(Paragraph("These recommendations have been dynamically derived based on conformance, bottleneck, carbon hotspot, and supplier risk metrics.", body_style))
            
            for r in recs:
                rec_block = []
                rec_block.append(Paragraph(f"<b>{r.get('title', '')}</b> [Priority: {r.get('priority', '')}]", h2_style))
                rec_block.append(Paragraph(str(r.get('description', '')), body_style))
                
                savings_text = []
                if r.get('estimated_emission_reduction', 0) > 0:
                    savings_text.append(f"Est. Emission Reduction: {r.get('estimated_emission_reduction'):,.1f} kg CO2e")
                if r.get('estimated_cost_reduction', 0) > 0:
                    savings_text.append(f"Est. Cost Savings: ${r.get('estimated_cost_reduction'):,.2f}")
                
                if savings_text:
                    rec_block.append(Paragraph(" | ".join(savings_text), ParagraphStyle('Savings', parent=body_style, fontName='Helvetica-Bold', textColor=colors.HexColor('#16A34A'))))
                
                rec_block.append(Spacer(1, 8))
                story.append(KeepTogether(rec_block))
        
        # Build Document
        doc.build(story, canvasmaker=NumberedCanvas)
        return output_path
