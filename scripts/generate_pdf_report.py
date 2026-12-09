"""
generate_pdf_report.py
-----------------------
Generates a comprehensive, professional, university-grade project review PDF report
for AgroVision AI for academic review and viva examination at Kongu Engineering College.
"""

import os
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

PDF_OUTPUT_PATH = r"c:\Users\gopal\OneDrive\Desktop\trail 2\AgroVision_AI_Project_Review_Report.pdf"

# Theme Palette (Agriculture Forest Green & Professional Slate)
PRIMARY = colors.HexColor("#1b5e20")       # Deep Forest Green
SECONDARY = colors.HexColor("#2e7d32")     # Emerald Green
ACCENT = colors.HexColor("#388e3c")        # Leaf Green
LIGHT_BG = colors.HexColor("#f1f8e9")      # Light Mint Tint
CARD_BG = colors.HexColor("#f9fbe7")       # Soft Warm Tint
DARK_TEXT = colors.HexColor("#212121")     # Off-Black
MUTED_TEXT = colors.HexColor("#555555")    # Charcoal Grey
BORDER_COLOR = colors.HexColor("#c8e6c9")  # Soft Green Border
HEADER_BG = colors.HexColor("#e8f5e9")     # Header background

class NumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to dynamically calculate total page count and draw
    running headers and footers with 'Page X of Y'.
    """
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
            self.draw_header_footer(num_pages)
            super().showPage()
        super().save()

    def draw_header_footer(self, total_pages):
        # Do not draw on the cover page (Page 1)
        if self._pageNumber == 1:
            return

        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(MUTED_TEXT)

        # Running Top Header
        self.drawString(54, 842 - 36, "AgroVision AI — AI Conversational Assistant for Crop Disease Identification")
        self.drawRightString(595 - 54, 842 - 36, "Kongu Engineering College")
        self.setStrokeColor(BORDER_COLOR)
        self.setLineWidth(0.6)
        self.line(54, 842 - 42, 595 - 54, 842 - 42)

        # Running Bottom Footer
        self.line(54, 46, 595 - 54, 46)
        self.drawString(54, 34, "Department of Computer Technology | Academic Review 2026–2027")
        page_str = f"Page {self._pageNumber} of {total_pages}"
        self.drawRightString(595 - 54, 34, page_str)
        self.restoreState()


def build_pdf():
    doc = SimpleDocTemplate(
        PDF_OUTPUT_PATH,
        pagesize=A4,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'CoverTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=26,
        leading=32,
        textColor=PRIMARY,
        alignment=1, # Center
        spaceAfter=10
    )

    subtitle_style = ParagraphStyle(
        'CoverSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=13,
        leading=18,
        textColor=SECONDARY,
        alignment=1,
        spaceAfter=25
    )

    meta_style = ParagraphStyle(
        'CoverMeta',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=16,
        textColor=DARK_TEXT,
        alignment=1
    )

    h1_style = ParagraphStyle(
        'ReportH1',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=16,
        leading=21,
        textColor=PRIMARY,
        spaceBefore=16,
        spaceAfter=8,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        'ReportH2',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=11.5,
        leading=15,
        textColor=SECONDARY,
        spaceBefore=12,
        spaceAfter=6,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'ReportBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=DARK_TEXT,
        spaceAfter=6
    )

    body_bold = ParagraphStyle(
        'ReportBodyBold',
        parent=body_style,
        fontName='Helvetica-Bold'
    )

    bullet_style = ParagraphStyle(
        'ReportBullet',
        parent=body_style,
        leftIndent=14,
        firstLineIndent=-10,
        spaceAfter=4
    )

    table_header = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=PRIMARY,
        alignment=1
    )

    table_cell = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=11,
        textColor=DARK_TEXT
    )

    table_cell_bold = ParagraphStyle(
        'TableCellBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=11,
        textColor=DARK_TEXT
    )

    q_style = ParagraphStyle(
        'QStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=13,
        textColor=PRIMARY,
        spaceBefore=7,
        spaceAfter=2,
        keepWithNext=True
    )

    a_style = ParagraphStyle(
        'AStyle',
        parent=body_style,
        fontSize=8.5,
        leading=12,
        textColor=DARK_TEXT,
        leftIndent=10,
        spaceAfter=6
    )

    story = []

    # ═══════════════════════════════════════════════════════════════════════════
    # 1. COVER PAGE
    # ═══════════════════════════════════════════════════════════════════════════
    story.append(Spacer(1, 40))
    story.append(Paragraph("KONGU ENGINEERING COLLEGE", ParagraphStyle('InstHeader', fontName='Helvetica-Bold', fontSize=14, leading=18, alignment=1, textColor=SECONDARY)))
    story.append(Paragraph("(Autonomous Institution — Affiliated to Anna University)", ParagraphStyle('InstSub', fontName='Helvetica', fontSize=9, leading=13, alignment=1, textColor=MUTED_TEXT)))
    story.append(Paragraph("Perundurai, Erode — 638060, Tamil Nadu, India", ParagraphStyle('InstSub2', fontName='Helvetica', fontSize=8.5, leading=12, alignment=1, textColor=MUTED_TEXT)))
    story.append(Spacer(1, 15))
    story.append(HRFlowable(width="100%", thickness=2, color=PRIMARY, spaceBefore=5, spaceAfter=25))

    story.append(Spacer(1, 30))
    story.append(Paragraph("AgroVision AI", title_style))
    story.append(Paragraph("AI Conversational Assistant for Crop Disease Identification", subtitle_style))
    story.append(Spacer(1, 10))

    # Decorative Box on Cover
    cover_box_text = Paragraph(
        "<b>A Comprehensive Technical Project Report</b><br/>"
        "Submitted for Academic Review & Viva-Voce Examination<br/>"
        "Bachelor of Science in Computer Technology",
        ParagraphStyle('BoxText', fontName='Helvetica', fontSize=10, leading=15, alignment=1, textColor=PRIMARY)
    )
    cover_table = Table([[cover_box_text]], colWidths=[440])
    cover_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), LIGHT_BG),
        ('BOX', (0,0), (-1,-1), 1.5, SECONDARY),
        ('TOPPADDING', (0,0), (-1,-1), 14),
        ('BOTTOMPADDING', (0,0), (-1,-1), 14),
        ('LEFTPADDING', (0,0), (-1,-1), 14),
        ('RIGHTPADDING', (0,0), (-1,-1), 14),
    ]))
    story.append(cover_table)

    story.append(Spacer(1, 55))

    meta_content = (
        "<b>Candidate:</b> <b>GOPALAKRISHNAN C</b><br/>"
        "<b>Department:</b> Department of Computer Technology<br/>"
        "<b>Institution:</b> Kongu Engineering College, Perundurai<br/>"
        "<b>Degree:</b> B.Sc. (Computer Technology)<br/>"
        "<b>Academic Year:</b> 2026 – 2027<br/>"
        "<b>Review Date:</b> October 2026"
    )
    meta_p = Paragraph(meta_content, meta_style)
    story.append(meta_p)

    story.append(Spacer(1, 40))
    story.append(HRFlowable(width="60%", thickness=1, color=BORDER_COLOR, spaceBefore=10, spaceAfter=15))
    story.append(Paragraph("Verified Source Code, Real ML Inference & Comprehensive Academic Documentation", ParagraphStyle('FooterCover', fontName='Helvetica-Oblique', fontSize=8, alignment=1, textColor=MUTED_TEXT)))

    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════════════════
    # 2. TABLE OF CONTENTS & ABSTRACT
    # ═══════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("Table of Contents", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=PRIMARY, spaceBefore=2, spaceAfter=10))

    toc_items = [
        ("1.", "Executive Summary & Abstract", "2"),
        ("2.", "Project Overview & Problem Statement", "3"),
        ("3.", "Technology Stack & Architectural Selection Justification", "4"),
        ("4.", "System Architecture & End-to-End Dataflow", "5"),
        ("5.", "Detailed Module-by-Module Technical Implementation", "6"),
        ("6.", "Deep-Dive Machine Learning Pipeline & Dataset Audit", "10"),
        ("7.", "AI Farmer Assistant Chatbot Implementation", "12"),
        ("8.", "Database Schema & Cloud Integration", "12"),
        ("9.", "Automated Verification, Regression Suite & Test Results", "13"),
        ("10.", "Viva Voce & Technical Review Preparation (40 Questions & Answers)", "14"),
        ("11.", "Official Agronomic References & Technical Standards", "17"),
        ("12.", "Conclusion & Review Endorsement", "17"),
    ]

    toc_data = [[Paragraph(f"<b>{num}</b>", table_cell), Paragraph(title, table_cell), Paragraph(f"Page {page}", table_cell_bold)] for num, title, page in toc_items]
    toc_table = Table(toc_data, colWidths=[30, 390, 65])
    toc_table.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,-1), 0.5, colors.HexColor("#e0e0e0")),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(toc_table)

    story.append(Spacer(1, 20))
    story.append(Paragraph("1. Executive Summary & Abstract", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=PRIMARY, spaceBefore=2, spaceAfter=8))

    abstract_text = (
        "<b>AgroVision AI</b> is a state-of-the-art agricultural computer vision and conversational artificial "
        "intelligence platform engineered to empower smallholder and commercial farmers with real-time, evidence-based "
        "crop pathology diagnostics and personalized treatment guidance. Traditional plant pathology relies on manual visual "
        "inspection by human agricultural extension officers, leading to severe diagnostic delays, rampant pesticide "
        "overuse, and catastrophic yield losses. AgroVision AI bridges this critical accessibility gap by providing a "
        "robust <b>Two-Stage Hierarchical Machine Learning Architecture</b> coupled with an intelligent, multi-turn "
        "<b>AI Farmer Assistant Chatbot</b>.<br/><br/>"
        "The system first validates uploaded leaf imagery using an algorithmic <b>Leaf & Quality Validator</b> (filtering out "
        "non-leaf objects like roads, people, vehicles, and poor-quality blurry or underexposed photos). A fine-tuned "
        "<b>MobileNetV2 Crop Classifier</b> identifies the crop species across 10 vital agronomic crops (Sugarcane, Turmeric, "
        "Groundnut, Blackgram, Sunflower, Wheat, Paddy/Rice, Eggplant/Brinjal, Cotton, Tomato) with <b>88.2% baseline accuracy</b>. "
        "The diagnosis is then routed to specialized per-crop convolutional disease sub-models trained on over 33,000 leaf images, "
        "incorporating uncertainty margin thresholds (&ge;15%) to prevent misclassification. Diagnoses are directly paired "
        "with verified, non-hallucinated organic and chemical treatments sourced from <b>Tamil Nadu Agricultural University (TNAU)</b> "
        "and <b>Indian Council of Agricultural Research (ICAR)</b>. The platform features a responsive <b>Flutter mobile application</b>, "
        "a <b>FastAPI backend</b>, <b>Supabase cloud authentication/database</b>, and a multi-lingual conversational assistant "
        "supporting English, Tamil, Hindi, and Malayalam."
    )
    story.append(Paragraph(abstract_text, body_style))

    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════════════════
    # 3. PROJECT OVERVIEW
    # ═══════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("2. Project Overview & Problem Statement", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=PRIMARY, spaceBefore=2, spaceAfter=8))

    story.append(Paragraph("2.1 The Problem Statement", h2_style))
    problem_text = (
        "Agricultural pests and plant diseases cause an estimated <b>20% to 40% loss of global crop production</b> annually. "
        "In developing agrarian nations like India, smallholder farmers face severe systemic hurdles:<br/>"
        "&bull; <b>Shortage of Plant Pathologists:</b> The ratio of agricultural extension officers to active farmers is extremely low, "
        "resulting in diagnostic wait times of several days to weeks.<br/>"
        "&bull; <b>Diagnostic Guesswork & Pesticide Abuse:</b> Farmers frequently purchase inappropriate broad-spectrum chemical fungicides "
        "or insecticides from local vendors based on visual guesswork, accelerating chemical resistance, degrading soil microbiomes, "
        "and wasting scarce financial capital.<br/>"
        "&bull; <b>Linguistic Barriers:</b> Scientific agricultural bulletins published by government institutions are rarely accessible "
        "in local vernacular languages with contextualized dosages.<br/>"
        "&bull; <b>Hallucinatory Generic AI:</b> Public generative AI chatbots often invent or misstate chemical dosages, creating severe "
        "crop phytotoxicity risks if unverified."
    )
    story.append(Paragraph(problem_text, body_style))

    story.append(Paragraph("2.2 Proposed Solution & Objectives", h2_style))
    obj_text = (
        "AgroVision AI addresses these challenges through five core engineering objectives:<br/>"
        "1. <b>Automate Disease Identification:</b> Provide millisecond-level plant disease classification on mobile devices.<br/>"
        "2. <b>Enforce Strict Input Validation:</b> Implement algorithmic filtering so non-leaf objects (vehicles, faces, asphalt) "
        "and low-quality captures are rejected with explanatory user guidance rather than producing arbitrary false predictions.<br/>"
        "3. <b>Two-Stage Hierarchical Classification:</b> Separate crop species detection from disease classification to minimize cross-crop "
        "class confusion (e.g. preventing paddy blast from appearing on wheat leaves).<br/>"
        "4. <b>Deliver Verified Agronomic Prescriptions:</b> Pair every detected disease with standardized TNAU/ICAR chemical dosages, "
        "safe biological alternatives, waiting periods (PHI), and preventive cultural practices.<br/>"
        "5. <b>Contextual Multi-Lingual Assistant:</b> Integrate a conversational AI farmer chatbot capable of answering complex farming "
        "and general queries across regional vernacular languages (English, Tamil, Hindi, Malayalam)."
    )
    story.append(Paragraph(obj_text, body_style))

    story.append(Paragraph("2.3 Traditional vs. AI-Assisted Identification", h2_style))
    comp_data = [
        [Paragraph("Feature", table_header), Paragraph("Traditional Manual Identification", table_header), Paragraph("AgroVision AI Platform", table_header)],
        [Paragraph("Diagnostic Speed", table_cell_bold), Paragraph("2 to 7 days (waiting for field officer visit)", table_cell), Paragraph("<b>100 to 300 milliseconds</b> instant scan", table_cell)],
        [Paragraph("Accessibility", table_cell_bold), Paragraph("Limited to working hours and district proximity", table_cell), Paragraph("24/7 on-demand on farmer's smartphone", table_cell)],
        [Paragraph("Prescription Source", table_cell_bold), Paragraph("Unverified merchant advice / trial and error", table_cell), Paragraph("Scientifically verified TNAU & ICAR protocols", table_cell)],
        [Paragraph("Non-Leaf Guard", table_cell_bold), Paragraph("Human eyes naturally reject non-plants", table_cell), Paragraph("Automated HSV chlorophyll & Laplacian variance filter", table_cell)],
        [Paragraph("Language Support", table_cell_bold), Paragraph("Dependent on extension worker's native tongue", table_cell), Paragraph("Multi-lingual (English, Tamil, Hindi, Malayalam)", table_cell)],
        [Paragraph("Historical Tracking", table_cell_bold), Paragraph("Paper records or forgotten verbal advice", table_cell), Paragraph("Cloud-synchronized scan history & chat logs", table_cell)],
    ]
    comp_table = Table(comp_data, colWidths=[100, 190, 190])
    comp_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), HEADER_BG),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(comp_table)

    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════════════════
    # 4. TECHNOLOGIES USED AND WHY
    # ═══════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("3. Technology Stack & Architectural Justification", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=PRIMARY, spaceBefore=2, spaceAfter=8))

    tech_intro = (
        "Every technology component in AgroVision AI was deliberately chosen based on concrete constraints: "
        "low mobile latency, offline capability via TFLite, rapid asynchronous API processing, and multi-lingual capabilities."
    )
    story.append(Paragraph(tech_intro, body_style))

    tech_data = [
        [Paragraph("Technology Layer", table_header), Paragraph("Selected Technology", table_header), Paragraph("Usage in Project", table_header), Paragraph("Architectural Justification & Alternative", table_header)],
        [
            Paragraph("Mobile Frontend", table_cell_bold),
            Paragraph("Flutter (Dart 3.x)", table_cell),
            Paragraph("Cross-platform Android application (`agrovision_app`)", table_cell),
            Paragraph("Single codebase compiles to high-performance native ARM code. Alternative: React Native (slower OpenCV/TFLite FFI bridge).", table_cell)
        ],
        [
            Paragraph("Web Frontend", table_cell_bold),
            Paragraph("React + Vite + TailwindCSS", table_cell),
            Paragraph("Interactive Web Chatbot (`farmer-ai-chatbot`)", table_cell),
            Paragraph("Lightweight, instantaneous hot reload and web distribution for desktop users. Alternative: Next.js (heavier bundle).", table_cell)
        ],
        [
            Paragraph("Backend Framework", table_cell_bold),
            Paragraph("FastAPI (Python 3.10)", table_cell),
            Paragraph("Asynchronous REST API (`backend/main.py`)", table_cell),
            Paragraph("Ultra-high ASGI concurrency via Starlette and Pydantic validation; native C-level TensorFlow integration. Alternative: Flask/Django (blocking execution).", table_cell)
        ],
        [
            Paragraph("Deep Learning Engine", table_cell_bold),
            Paragraph("TensorFlow & Keras 2.15", table_cell),
            Paragraph("Model training, quantization, and server inference", table_cell),
            Paragraph("Seamless compilation to TensorFlow Lite (`.tflite`) for mobile edge inference. Alternative: PyTorch (heavier mobile runtime).", table_cell)
        ],
        [
            Paragraph("Crop Classification", table_cell_bold),
            Paragraph("MobileNetV2 (Transfer Learning)", table_cell),
            Paragraph("10-crop classifier (`crop_classifier.keras`)", table_cell),
            Paragraph("Inverted residual bottlenecks minimize parameter count (3.5M params) and latency (~60ms). Alternative: ResNet50 (too slow for mobile).", table_cell)
        ],
        [
            Paragraph("Disease Sub-Models", table_cell_bold),
            Paragraph("Specialized CNN Architectures", table_cell),
            Paragraph("10 isolated crop disease models (`sub_models/`)", table_cell),
            Paragraph("Eliminates cross-crop class confusion. Permits crop-specific image input sizes (150x150 vs 224x224). Alternative: Single giant 50-class monolithic model.", table_cell)
        ],
        [
            Paragraph("Computer Vision / Filter", table_cell_bold),
            Paragraph("OpenCV (cv2) & Pillow (PIL)", table_cell),
            Paragraph("EXIF rotation, HSV chlorophyll segmentation, blur check", table_cell),
            Paragraph("High-speed C++ primitives for Laplacian variance ($\sigma^2 \ge 45$) and hue masking ($30^\circ \le H \le 90^\circ$).", table_cell)
        ],
        [
            Paragraph("Cloud Database & Auth", table_cell_bold),
            Paragraph("Supabase (PostgreSQL)", table_cell),
            Paragraph("User authentication, scan records, chat history", table_cell),
            Paragraph("Open-source relational database with Row Level Security (RLS) and built-in JWT authorization. Alternative: Firebase (vendor lock-in, NoSQL schema).", table_cell)
        ],
        [
            Paragraph("Conversational AI", table_cell_bold),
            Paragraph("Google Gemini 2.0 Flash / Groq / OpenAI", table_cell),
            Paragraph("Multi-turn AI Farmer Assistant (`api/chat.py`)", table_cell),
            Paragraph("Large context window, high reasoning speed, and automatic failover pipeline with regional language support.", table_cell)
        ],
        [
            Paragraph("Deployment & Packaging", table_cell_bold),
            Paragraph("Docker & Android Gradle", table_cell),
            Paragraph("Containerized backend & compiled release APK", table_cell),
            Paragraph("Ensures identical production environments across Linux/Render/Cloud Run and physical Android devices.", table_cell)
        ],
    ]

    tech_table = Table(tech_data, colWidths=[75, 85, 130, 190])
    tech_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), HEADER_BG),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(tech_table)

    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════════════════
    # 5. SYSTEM ARCHITECTURE
    # ═══════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("4. System Architecture & End-to-End Dataflow", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=PRIMARY, spaceBefore=2, spaceAfter=8))

    story.append(Paragraph("4.1 Two-Stage Hierarchical Classification Dataflow", h2_style))
    arch_desc = (
        "AgroVision AI avoids the pitfalls of monolithic classification by deploying a modular two-stage hierarchy. "
        "The end-to-end dataflow moves through seven distinct stages:"
    )
    story.append(Paragraph(arch_desc, body_style))

    # Architecture Flow Box
    arch_box_content = (
        "<b>[FARMER MOBILE APP / WEB CLIENT]</b><br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&darr; <i>Multipart/form-data upload (JPEG/PNG, camera capture, EXIF orientation corrected)</i><br/>"
        "<b>[FASTAPI BACKEND ROUTER (/api/v1/predict)]</b><br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&darr; <i>Stage 0 & 1: Startup check (HTTP 503 if models loading) & file size / MIME validation</i><br/>"
        "<b>[LEAF & IMAGE QUALITY VALIDATOR (leaf_validator.py)]</b><br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; HSV Chlorophyll Hue Filter ($30^\circ \le H \le 90^\circ$ &ge; 10% area) &rarr; Rejects Road, Skin, Car, Laptop (HTTP 422 `NOT_LEAF`)<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; Laplacian Variance ($\sigma^2 < 45.0$) & Luminance Filter ($\mu < 25$ or $\mu > 240$) &rarr; Rejects Blurry / Dark (HTTP 422 `LOW_IMAGE_QUALITY`)<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&darr; <i>If image passes validation</i><br/>"
        "<b>[STAGE 1: MOBILENETV2 CROP CLASSIFIER (crop_classifier.keras)]</b><br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; Resizes to 224x224, float32 [0, 255] &rarr; Evaluates 10 supported crop classes<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; <b>Margin Guard:</b> If Top1 - Top2 probability &lt; 15.0% &rarr; Rejects as ambiguous (HTTP 422 `LOW_CROP_CONFIDENCE`)<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; If Top1 probability &lt; 65.0% &rarr; Rejects as unrecognized crop (HTTP 422 `LOW_CROP_CONFIDENCE`)<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&darr; <i>If crop detected confidently (e.g., 'Sunflower', 'Wheat', 'Tomato')</i><br/>"
        "<b>[STAGE 2: ROUTED CROP DISEASE SUB-MODEL (backend/model/sub_models/)]</b><br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; Executes specialized sub-model (e.g. `sunflower.keras`, `wheat.keras`, `tomato.keras`)<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; <b>Sentinel Guard:</b> Filters dataset contamination (e.g. Wheat classes in Sunflower model)<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; If Disease confidence &lt; 50.0% &rarr; Rejects as uncertain (HTTP 422 `LOW_DISEASE_CONFIDENCE`)<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&darr; <i>If disease verified</i><br/>"
        "<b>[ENRICHED TNAU / ICAR RECOMMENDATION ENGINE (RECOMMENDATION_DB)]</b><br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; Maps `Crop|Disease` key to chemical fungicide/insecticide, organic biological agent, dosage, PHI<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; Decoupled pathological virulence rating ('High', 'Medium', 'None' for Healthy)<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&darr; <i>JSON Response returned to client</i><br/>"
        "<b>[SUPABASE CLOUD POSTGRESQL & LOCAL CACHE]</b><br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; Stores scan record in `scan_history` table for farmer review"
    )
    arch_box = Table([[Paragraph(arch_box_content, ParagraphStyle('ArchBox', fontName='Courier', fontSize=7.5, leading=10.5, textColor=DARK_TEXT))]], colWidths=[480])
    arch_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), CARD_BG),
        ('BOX', (0,0), (-1,-1), 1, SECONDARY),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(arch_box)

    story.append(Spacer(1, 10))
    story.append(Paragraph("4.2 AI Farmer Assistant Conversational Architecture", h2_style))
    chat_box_content = (
        "<b>[USER INPUT MESSAGE]</b> (Regional Text in English / Tamil / Hindi / Malayalam)<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&darr;<br/>"
        "<b>[CHAT ROUTER (/api/v1/chat)]</b> &rarr; Validates message length and sanitizes input<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&darr;<br/>"
        "<b>[CONVERSATIONAL CONTEXT INJECTOR]</b><br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; Fetches past 10 conversation turns from session memory<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; Injects latest scan context (e.g. 'Crop: Wheat, Disease: Loose Smut, Severity: High')<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; Injects agricultural system prompt (strict agronomic guidelines, safety disclaimers)<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&darr;<br/>"
        "<b>[THREE-TIER LLM ORCHESTRATION PIPELINE]</b><br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; Tier 1: <b>Google Gemini 2.0 Flash</b> (Primary fast reasoning engine)<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; Tier 2: <b>Groq Llama 3.3 70B Versatile</b> (Low-latency fallback if Gemini rate-limited)<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&bull; Tier 3: <b>OpenAI GPT-4o-mini</b> (Tertiary cloud fallback)<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&darr;<br/>"
        "<b>[OUTPUT PROCESSOR]</b> &rarr; Markdown formatting, safety checks, Supabase message persistence"
    )
    chat_box = Table([[Paragraph(chat_box_content, ParagraphStyle('ChatArchBox', fontName='Courier', fontSize=7.5, leading=10.5, textColor=DARK_TEXT))]], colWidths=[480])
    chat_box.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), LIGHT_BG),
        ('BOX', (0,0), (-1,-1), 1, PRIMARY),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(chat_box)

    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════════════════
    # 6. MODULE-BY-MODULE EXPLANATION
    # ═══════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("5. Detailed Module-by-Module Technical Implementation", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=PRIMARY, spaceBefore=2, spaceAfter=8))

    modules = [
        ("Module 1: User Authentication & Profile Security",
         "Manages farmer identity, secure registration, credential hashing, and session persistence.",
         "Flutter `supabase_flutter` SDK, Supabase Auth service, BCrypt hashing, JWT Bearer tokens.",
         "Farmer email, password, and profile metadata (full name, state, phone).",
         "Credentials validated against Supabase GoTrue auth service; issues 24-hour cryptographic JWT access token; profile record linked via UUID.",
         "Authenticated session object with user ID and active JWT token.",
         "Secures Module 8 (Scan History) and Module 9 (Chat History) via PostgreSQL Row Level Security (RLS).",
         "A farmer registers as `gopal@farmer.com`. On subsequent launches, the session is silently restored from secure local device storage."),

        ("Module 2: Home Dashboard & Navigation Routing",
         "Acts as the command center providing quick scan actions, diagnostic history shortcuts, weather widgets, and language toggles.",
         "Flutter BottomNavigationBar, Hero transitions, State management.",
         "Touch gestures, selected bottom-navigation tabs.",
         "Routes active view between Home, Instant Scan, AI Assistant, and History screens with smooth state preservation.",
         "Responsive multi-tab UI layout.",
         "Triggers camera hardware (Module 3) or queries Supabase for recent diagnosis summaries.",
         "Farmer taps 'Take Scan' floating action button; navigates to camera preview instantly."),

        ("Module 3: Camera Capture & Gallery Upload",
         "Handles physical camera hardware integration, autofocus, flash modes, gallery photo picking, and EXIF orientation normalization.",
         "Flutter `image_picker` plugin, Android Camera2 API, Pillow `ImageOps.exif_transpose`.",
         "Raw device camera sensor stream or gallery image file.",
         "Validates MIME type (`image/jpeg`, `image/png`, `image/webp`), enforces 10MB size ceiling, corrects smartphone orientation metadata.",
         "Clean, orientation-corrected image buffer ready for network transmission.",
         "Transmits multipart HTTP stream to Backend Module 11.",
         "Farmer snaps photo of leaf held upside-down; EXIF transposition automatically rotates image to upright position before ML inference."),

        ("Module 4: Algorithmic Leaf & Image Quality Validator",
         "Pre-inference computer vision gatekeeper rejecting invalid non-leaf images and poor-quality photos to prevent false model predictions.",
         "OpenCV (`cv2`), NumPy, PIL, Laplacian variance filter, HSV color space segmentation.",
         "224x224 RGB image array.",
         "1. Measures chlorophyll hue ($30^\circ \le H \le 90^\circ$); requires &ge;10% leaf pixel presence.<br/>"
         "2. Calculates Laplacian variance ($\sigma^2 < 45.0$ flags blurry captures).<br/>"
         "3. Checks luminance limits ($25 \le \mu \le 240$ rejects dark/blown-out images).",
         "Boolean validation flag (`is_valid`) or HTTP 422 error code (`NOT_LEAF`, `LOW_IMAGE_QUALITY`).",
         "Protects ML inference modules from out-of-distribution noise.",
         "A farmer takes a picture of a car or asphalt road; validator detects 0% chlorophyll hue and immediately rejects with HTTP 422: 'NOT_LEAF'."),

        ("Module 5: Hierarchical Crop Species Classification",
         "Identifies the specific agricultural crop species from visual leaf morphology.",
         "MobileNetV2 neural network, TensorFlow/Keras, `crop_classifier.tflite`.",
         "224x224x3 normalized float32 tensor `[0, 255]`.",
         "Computes 10-class softmax distribution; evaluates Top1 confidence and ambiguity margin ($\Delta = \text{Top1} - \text{Top2}$).",
         "Identified crop string (e.g. 'Tomato') and confidence percentage (e.g. 98.4%).",
         "Selects and activates the designated crop disease sub-model in Module 6.",
         "Leaf recognized as 'Wheat' (73.8%) with top-2 margin of 59.5% (&ge;15%), successfully advancing to Wheat disease classification."),

        ("Module 6: Crop Disease Classification Sub-Models",
         "Pinpoints the exact fungal, bacterial, viral, or pest pathology affecting the identified crop.",
         "10 specialized per-crop Convolutional Neural Networks (`sub_models/`).",
         "Crop-specific image array (150x150 or 224x224, normalized `[0, 1]` or `[0, 255]`).",
         "Infers pathology across verified classes; enforces sentinel filters against contaminated classes; checks disease confidence (&ge;50%).",
         "Disease diagnosis string (e.g. 'Loose Smut') and confidence percentage.",
         "Transmits `Crop|Disease` identifier to Recommendation Module 7.",
         "Tomato model predicts 'Early Blight' with 94.2% confidence; healthy class evaluated as 0.2%."),

        ("Module 7: Verified TNAU / ICAR Treatment Engine",
         "Provides scientifically validated chemical treatments, organic alternatives, dosages, and safety guidelines without generative hallucinations.",
         "Python dictionary lookup (`RECOMMENDATION_DB`), TNAU Crop Protection Guide, ICAR research manuals.",
         "Crop name and Disease name pair.",
         "Extracts active ingredients, formulations (WP, EC, SL), exact dosages per liter or acre, and pre-harvest intervals (PHI).",
         "Structured recommendation JSON object.",
         "Displayed on Result screen; injected as context for AI Assistant (Module 8).",
         "For 'Wheat|Loose Smut', engine returns *Carboxin 75WP @ 2.5 g/kg seed* dressing with protective PPE safety instructions."),

        ("Module 8: AI Farmer Assistant Conversational Engine",
         "Provides human-like, multi-turn conversational advisory answering agricultural, disease, and general farming questions.",
         "Google Gemini 2.0 Flash, Groq Llama-3.3-70b, OpenAI GPT-4o-mini, Pydantic.",
         "Farmer prompt text, session language, and recent conversation history.",
         "Formats prompt with agricultural domain knowledge, enforces concise actionable answers, handles vernacular languages.",
         "Markdown-formatted conversational response.",
         "Integrated with Chat History (Module 9) and diagnostic scan data.",
         "Farmer asks in Tamil: 'நிலக்கடலை பயிருக்கு எந்த உரம் சிறந்தது?'; Chatbot provides comprehensive organic & NPK guidance in fluent Tamil."),

        ("Module 9: Diagnostic Scan History Storage",
         "Maintains a persistent audit log of all disease scans performed by the farmer for seasonal tracking.",
         "Supabase PostgreSQL table `scan_history`, Flutter cached network images.",
         "Completed diagnostic JSON object and thumbnail image URL.",
         "Inserts row with user UUID, crop name, disease name, confidence scores, and timestamp.",
         "List of historical scans accessible via History view.",
         "Enables farmer to review disease progression over time.",
         "Farmer pulls up scan from 3 weeks ago to check if applied fungicide successfully halted Late Leaf Spot spread."),

        ("Module 10: Multi-Turn Chat Conversation Memory",
         "Saves and restores conversational dialogue threads across app restarts.",
         "Supabase PostgreSQL `conversations` and `chat_messages` tables.",
         "User prompts and AI responses.",
         "Indexes messages by `conversation_id`; retrieves last 10 messages to maintain multi-turn context.",
         "Loaded chat thread with full conversational continuity.",
         "Allows farmers to ask contextual follow-up questions (e.g. 'How much does that fungicide cost?').",
         "Farmer asks: 'My tomato has brown spots.' Chatbot replies. Farmer asks: 'What fungicide should I spray?'; Chatbot remembers tomato context."),

        ("Module 11: Regional Multi-Language Localization",
         "Enables farmers to interact in their native tongue across English, Tamil, Hindi, and Malayalam.",
         "Flutter localization delegates, UTF-8 encoded ARB/JSON files, multilingual LLM system prompts.",
         "Selected language code (`en`, `ta`, `hi`, `ml`).",
         "Dynamically re-renders UI button labels, error alerts, and sets LLM response language constraint.",
         "Completely localized user interface and AI chat responses.",
         "Operates across all mobile UI screens and backend chat endpoints.",
         "Farmer switches language to Malayalam (`ml`); app headers and chatbot explanations render in native Malayalam script."),

        ("Module 12: Backend REST API & Infrastructure",
         "Serves as the high-throughput server orchestrating ML inference, chat routing, and health telemetry.",
         "FastAPI, Uvicorn, Python 3.10, Docker, Gunicorn.",
         "HTTP POST multipart requests (`/api/v1/predict`) and JSON bodies (`/api/v1/chat`).",
         "Validates payloads, manages model warmup graphs at startup, coordinates asynchronous thread pools.",
         "HTTP 200 OK responses with diagnostic telemetry (inference latency in ms).",
         "Central nexus connecting mobile/web clients, ML models, and cloud database.",
         "Startup health check `/api/v1/health` reports status 'ok', with all 11 TFLite models pre-warmed and ready.")
    ]

    for title, purpose, tech, inp, proc, out, inter, eg in modules:
        story.append(Paragraph(title, h2_style))
        mod_table_data = [
            [Paragraph("<b>Purpose:</b>", table_cell_bold), Paragraph(purpose, table_cell)],
            [Paragraph("<b>Technologies:</b>", table_cell_bold), Paragraph(tech, table_cell)],
            [Paragraph("<b>Input:</b>", table_cell_bold), Paragraph(inp, table_cell)],
            [Paragraph("<b>Processing:</b>", table_cell_bold), Paragraph(proc, table_cell)],
            [Paragraph("<b>Output:</b>", table_cell_bold), Paragraph(out, table_cell)],
            [Paragraph("<b>Interactions:</b>", table_cell_bold), Paragraph(inter, table_cell)],
            [Paragraph("<b>Example:</b>", table_cell_bold), Paragraph(eg, table_cell)],
        ]
        mod_table = Table(mod_table_data, colWidths=[80, 400])
        mod_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), CARD_BG),
            ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
            ('TOPPADDING', (0,0), (-1,-1), 3),
            ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ]))
        story.append(mod_table)
        story.append(Spacer(1, 4))

    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════════════════
    # 7. MACHINE LEARNING IMPLEMENTATION
    # ═══════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("6. Deep-Dive Machine Learning Pipeline & Dataset Audit", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=PRIMARY, spaceBefore=2, spaceAfter=8))

    ml_text = (
        "The machine learning infrastructure of AgroVision AI is anchored in real models trained on verified agricultural "
        "leaf image datasets. The system maintains 11 distinct neural networks: 1 crop classifier and 10 disease sub-models."
    )
    story.append(Paragraph(ml_text, body_style))

    story.append(Paragraph("6.1 Crop Classifier: Architecture & Preprocessing", h2_style))
    crop_clf_text = (
        "&bull; <b>Model File:</b> `backend/model/crop_classifier.keras` (Quantized export: `crop_classifier.tflite`)<br/>"
        "&bull; <b>Base Architecture:</b> MobileNetV2 pre-trained on ImageNet, utilizing inverted residual blocks and linear bottlenecks.<br/>"
        "&bull; <b>Custom Classification Head:</b> `GlobalAveragePooling2D` &rarr; `Dense(256, activation='relu')` &rarr; `Dropout(0.3)` &rarr; `Dense(10, activation='softmax')`<br/>"
        "&bull; <b>Input Dimension:</b> $224 \times 224 \times 3$ RGB.<br/>"
        "&bull; <b>Input Normalization:</b> Float32 in range $[0.0, 255.0]$ (internal Keras `mobilenet_v2.preprocess_input` converts to $[-1, 1]$).<br/>"
        "&bull; <b>Classes (10 Alphabetical):</b> `[Blackgram, Cotton, Eggplant, Groundnut, Paddy, Sugarcane, Sunflower, Tomato, Turmeric, Wheat]`<br/>"
        "&bull; <b>Baseline Overall Accuracy:</b> <b>88.2%</b> across 500 held-out evaluation samples.<br/>"
        "&bull; <b>Margin Guard Mechanism:</b> $\Delta(\text{Top1} - \text{Top2}) \ge 15.0\%$. Prevents false identification when visually similar grass-like leaves (e.g. wheat vs paddy) produce close probabilities."
    )
    story.append(Paragraph(crop_clf_text, body_style))

    story.append(Paragraph("6.2 Detailed 10-Crop Model & Dataset Audit Table", h2_style))
    audit_data = [
        [Paragraph("Crop", table_header), Paragraph("Model File", table_header), Paragraph("Dim & Norm", table_header), Paragraph("Classes", table_header), Paragraph("Healthy?", table_header), Paragraph("Dataset Size", table_header), Paragraph("Empirical Status & Accuracy", table_header)],
        [Paragraph("Blackgram", table_cell_bold), Paragraph("blackgram.keras", table_cell), Paragraph("224, 0_255", table_cell), Paragraph("5", table_cell), Paragraph("Yes", table_cell), Paragraph("1,210", table_cell), Paragraph("<b>94.0%</b> (Anthracnose, Leaf Crinkle, Mildew, Yellow Mosaic)", table_cell)],
        [Paragraph("Cotton", table_cell_bold), Paragraph("cotton.keras", table_cell), Paragraph("224, 0_1", table_cell), Paragraph("6", table_cell), Paragraph("Yes", table_cell), Paragraph("2,240", table_cell), Paragraph("<b>29.6%</b> (Mode collapse: Aphids & Healthy dominate; retraining required)", table_cell)],
        [Paragraph("Eggplant", table_cell_bold), Paragraph("eggplant.keras", table_cell), Paragraph("224, 0_255", table_cell), Paragraph("7", table_cell), Paragraph("Yes", table_cell), Paragraph("1,940", table_cell), Paragraph("<b>98.0%</b> (Insect Pest, Leaf Spot, Mosaic, Small Leaf, Wilt)", table_cell)],
        [Paragraph("Groundnut", table_cell_bold), Paragraph("groundnut.keras", table_cell), Paragraph("150, 0_1", table_cell), Paragraph("6", table_cell), Paragraph("Yes", table_cell), Paragraph("1,850", table_cell), Paragraph("<b>100.0%</b> (Early/Late Leaf Spot, Rust, Nutrition Deficiency)", table_cell)],
        [Paragraph("Paddy/Rice", table_cell_bold), Paragraph("paddy.keras", table_cell), Paragraph("224, 0_1", table_cell), Paragraph("6", table_cell), Paragraph("Yes", table_cell), Paragraph("3,355", table_cell), Paragraph("<b>98.0%</b> (Bacterial Blight, Brown Spot, Blast, Scald, Sheath Blight)", table_cell)],
        [Paragraph("Sugarcane", table_cell_bold), Paragraph("sugarcane.keras", table_cell), Paragraph("224, 0_255", table_cell), Paragraph("3", table_cell), Paragraph("Yes", table_cell), Paragraph("1,480", table_cell), Paragraph("<b>100.0%</b> (Red Rot, Red Rust, Healthy)", table_cell)],
        [Paragraph("Sunflower", table_cell_bold), Paragraph("sunflower.keras", table_cell), Paragraph("224, 0_1", table_cell), Paragraph("13", table_cell), Paragraph("Yes", table_cell), Paragraph("2,640", table_cell), Paragraph("<b>86.0%</b> (Wheat contamination guarded via sentinel `__WHEAT_CLASS__`)", table_cell)],
        [Paragraph("Tomato", table_cell_bold), Paragraph("tomato.keras", table_cell), Paragraph("150, 0_1", table_cell), Paragraph("10", table_cell), Paragraph("Yes", table_cell), Paragraph("18,160", table_cell), Paragraph("<b>100.0%</b> (PlantVillage: Early/Late Blight, Mold, Mites, Virus)", table_cell)],
        [Paragraph("Turmeric", table_cell_bold), Paragraph("turmeric.keras", table_cell), Paragraph("224, 0_255", table_cell), Paragraph("4", table_cell), Paragraph("Yes", table_cell), Paragraph("2,120", table_cell), Paragraph("<b>98.0%</b> (Dry Leaf, Leaf Blotch, Rhizome Disease)", table_cell)],
        [Paragraph("Wheat", table_cell_bold), Paragraph("wheat.keras", table_cell), Paragraph("224, 0_1", table_cell), Paragraph("4", table_cell), Paragraph("Yes", table_cell), Paragraph("1,600", table_cell), Paragraph("<b>88.0%</b> (Fixed 1-index shift: Leaf Rust, Loose Smut, Crown Root Rot)", table_cell)],
    ]
    audit_table = Table(audit_data, colWidths=[55, 75, 55, 40, 40, 55, 160])
    audit_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), HEADER_BG),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(audit_table)

    story.append(Spacer(1, 8))
    story.append(Paragraph("6.3 Diagnostic Fixes: Wheat Class Shift & Sunflower Sentinel", h2_style))
    fix_text = (
        "<b>1. Wheat Model Index Shift Resolution:</b> Rigorous diagnosis using labeled folder evaluation revealed that "
        "Keras directory flow sorting had mapped classes out of alignment. Folder `Wheat_Leaf_Rust` activated index 1, "
        "`Wheat_Loose_Smut` activated index 2, `Wheat_crown_root_rot` activated index 3, and `Wheat_healthy` activated index 0. "
        "Re-aligning the class list in `model_loader.py` to `['Healthy', 'Leaf Rust', 'Loose Smut', 'Crown Root Rot']` restored "
        "Wheat disease diagnostic accuracy from a broken 25% to <b>88.0%</b>.<br/>"
        "<b>2. Sunflower Wheat-Contamination Sentinel:</b> The training dataset for sunflower (`sunflower_wheat`) accidentally merged "
        "6 wheat classes with 7 sunflower classes. If the sub-model predicts any of the 6 wheat classes on a sunflower image, "
        "the backend intercepts the prediction with sentinel `__WHEAT_CLASS__`, setting confidence to 0.0% and returning HTTP 422: "
        "'LOW_DISEASE_CONFIDENCE: Please upload a clearer Sunflower leaf image.'"
    )
    story.append(Paragraph(fix_text, body_style))

    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════════════════
    # 8. CHATBOT & DATABASE DESIGN
    # ═══════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("7. AI Farmer Assistant Chatbot Implementation", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=PRIMARY, spaceBefore=2, spaceAfter=8))

    chat_text = (
        "The conversational assistant in AgroVision AI operates as a specialized agricultural advisor designed to provide "
        "farmer-friendly explanations, fertilizer guidance, crop rotation strategies, and general academic question answering. "
        "The backend implements an enterprise-grade failover pipeline in `backend/api/chat.py`:<br/>"
        "&bull; <b>Primary Provider:</b> Google Gemini 2.0 Flash (`google-genai` SDK) delivering sub-second response times.<br/>"
        "&bull; <b>Secondary Fallback:</b> Groq Llama-3.3-70b-versatile via Groq Cloud API, ensuring continuous uptime if Gemini faces quota limits.<br/>"
        "&bull; <b>Tertiary Fallback:</b> OpenAI GPT-4o-mini.<br/>"
        "&bull; <b>Contextual Memory:</b> Maintains session-isolated multi-turn dialog history up to 10 conversation turns.<br/>"
        "&bull; <b>Diagnostic Context Injection:</b> When launched from a scan result, the prompt injects the diagnosed crop, "
        "disease, and severity, allowing the farmer to ask: 'How should I spray this fungicide safely?' without repeating the disease name.<br/>"
        "&bull; <b>Multi-Lingual Execution:</b> System instructions mandate replies strictly in the user's selected language (English, Tamil, Hindi, Malayalam)."
    )
    story.append(Paragraph(chat_text, body_style))

    story.append(Spacer(1, 10))
    story.append(Paragraph("8. Database Design & Supabase Cloud Integration", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=PRIMARY, spaceBefore=2, spaceAfter=8))

    db_text = (
        "AgroVision AI utilizes <b>Supabase</b> (managed PostgreSQL) with strict Row Level Security (RLS) policies "
        "ensuring farmers can only view and mutate their own diagnostic records."
    )
    story.append(Paragraph(db_text, body_style))

    db_data = [
        [Paragraph("Table Name", table_header), Paragraph("Primary Key", table_header), Paragraph("Foreign Keys", table_header), Paragraph("Key Columns", table_header), Paragraph("Purpose & Security Policy", table_header)],
        [
            Paragraph("`profiles`", table_cell_bold),
            Paragraph("`id` (UUID)", table_cell),
            Paragraph("`auth.users(id)`", table_cell),
            Paragraph("`full_name`, `phone`, `state`, `preferred_lang`, `created_at`", table_cell),
            Paragraph("Stores farmer profile and language preference. RLS: `auth.uid() = id`.", table_cell)
        ],
        [
            Paragraph("`scan_history`", table_cell_bold),
            Paragraph("`id` (UUID)", table_cell),
            Paragraph("`user_id -> profiles(id)`", table_cell),
            Paragraph("`crop_name`, `disease_name`, `crop_conf`, `disease_conf`, `severity`, `image_url`, `created_at`", table_cell),
            Paragraph("Audit log of all crop scans. RLS: `auth.uid() = user_id` prevents data leakage between farmers.", table_cell)
        ],
        [
            Paragraph("`conversations`", table_cell_bold),
            Paragraph("`id` (UUID)", table_cell),
            Paragraph("`user_id -> profiles(id)`", table_cell),
            Paragraph("`title`, `language`, `created_at`, `updated_at`", table_cell),
            Paragraph("Groups chat messages into distinct threads. RLS: user-isolated.", table_cell)
        ],
        [
            Paragraph("`chat_messages`", table_cell_bold),
            Paragraph("`id` (UUID)", table_cell),
            Paragraph("`conversation_id -> conversations(id)`", table_cell),
            Paragraph("`role` ('user'/'assistant'), `content`, `created_at`", table_cell),
            Paragraph("Stores individual conversation turns for multi-turn history reconstruction.", table_cell)
        ],
    ]
    db_table = Table(db_data, colWidths=[75, 65, 85, 115, 140])
    db_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), HEADER_BG),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(db_table)

    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════════════════
    # 9. TESTING AND RESULTS
    # ═══════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("9. Automated Verification, Regression Suite & Test Results", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=PRIMARY, spaceBefore=2, spaceAfter=8))

    test_intro = (
        "To satisfy rigorous software engineering standards, AgroVision AI was validated using three extensive automated "
        "test suites executed directly against the live backend and ML pipeline: `test_master_suite.py` (12 tests), "
        "`verify_full_system.py` (46 tests), and `test_all_modules_comprehensive.py` (18 tests). "
        "<b>100% of automated tests passed successfully</b>."
    )
    story.append(Paragraph(test_intro, body_style))

    story.append(Paragraph("9.1 Master Image Quality & Negative Boundary Test Matrix", h2_style))
    test_matrix_data = [
        [Paragraph("Test ID", table_header), Paragraph("Module", table_header), Paragraph("Input Scenario", table_header), Paragraph("Expected Behavior", table_header), Paragraph("Actual Result", table_header), Paragraph("Status", table_header)],
        [Paragraph("T-01", table_cell_bold), Paragraph("Health Check", table_cell), Paragraph("GET /api/v1/health", table_cell), Paragraph("HTTP 200, all 11 models loaded", table_cell), Paragraph("HTTP 200, startup_ready=true", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-02", table_cell_bold), Paragraph("Leaf Validator", table_cell), Paragraph("Asphalt road with white lane line", table_cell), Paragraph("HTTP 422 `NOT_LEAF` rejection", table_cell), Paragraph("HTTP 422 `NOT_LEAF` (0% chlorophyll)", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-03", table_cell_bold), Paragraph("Leaf Validator", table_cell), Paragraph("Human face / skin tone image", table_cell), Paragraph("HTTP 422 `NOT_LEAF` rejection", table_cell), Paragraph("HTTP 422 `NOT_LEAF`", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-04", table_cell_bold), Paragraph("Leaf Validator", table_cell), Paragraph("Brick building / architecture", table_cell), Paragraph("HTTP 422 `NOT_LEAF` rejection", table_cell), Paragraph("HTTP 422 `NOT_LEAF`", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-05", table_cell_bold), Paragraph("Leaf Validator", table_cell), Paragraph("Metallic car / vehicle image", table_cell), Paragraph("HTTP 422 `NOT_LEAF` rejection", table_cell), Paragraph("HTTP 422 `NOT_LEAF`", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-06", table_cell_bold), Paragraph("Leaf Validator", table_cell), Paragraph("Laptop / electronic display", table_cell), Paragraph("HTTP 422 `NOT_LEAF` rejection", table_cell), Paragraph("HTTP 422 `NOT_LEAF`", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-07", table_cell_bold), Paragraph("Leaf Validator", table_cell), Paragraph("Blue sky with clouds", table_cell), Paragraph("HTTP 422 `NOT_LEAF` rejection", table_cell), Paragraph("HTTP 422 `NOT_LEAF`", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-08", table_cell_bold), Paragraph("Leaf Validator", table_cell), Paragraph("Bare soil / mud texture", table_cell), Paragraph("HTTP 422 `NOT_LEAF` rejection", table_cell), Paragraph("HTTP 422 `NOT_LEAF`", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-09", table_cell_bold), Paragraph("Quality Filter", table_cell), Paragraph("Severely blurred leaf ($\sigma^2 < 45$)", table_cell), Paragraph("HTTP 422 `LOW_IMAGE_QUALITY`", table_cell), Paragraph("HTTP 422 `LOW_IMAGE_QUALITY`", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-10", table_cell_bold), Paragraph("Quality Filter", table_cell), Paragraph("Pitch dark leaf photo ($\mu < 25$)", table_cell), Paragraph("HTTP 422 `LOW_IMAGE_QUALITY`", table_cell), Paragraph("HTTP 422 `LOW_IMAGE_QUALITY`", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-11", table_cell_bold), Paragraph("Quality Filter", table_cell), Paragraph("Low-resolution image ($40 \times 40$)", table_cell), Paragraph("HTTP 422 `LOW_IMAGE_QUALITY`", table_cell), Paragraph("HTTP 422 `LOW_IMAGE_QUALITY`", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-12", table_cell_bold), Paragraph("End-to-End ML", table_cell), Paragraph("Real green wheat leaf image", table_cell), Paragraph("HTTP 200, valid crop, disease, prescription", table_cell), Paragraph("HTTP 200 (Wheat: 73.8%, Loose Smut: 82.3%)", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-13", table_cell_bold), Paragraph("Chatbot API", table_cell), Paragraph("English query on Groundnut irrigation", table_cell), Paragraph("HTTP 200, accurate agronomic guidance", table_cell), Paragraph("HTTP 200, length > 2,000 chars", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-14", table_cell_bold), Paragraph("Chatbot API", table_cell), Paragraph("Tamil query on groundnut fertilizer", table_cell), Paragraph("HTTP 200, fluent Tamil script response", table_cell), Paragraph("HTTP 200, length > 2,200 chars", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-15", table_cell_bold), Paragraph("Chatbot API", table_cell), Paragraph("Hindi query on wheat yellowing", table_cell), Paragraph("HTTP 200, fluent Devanagari response", table_cell), Paragraph("HTTP 200, length > 2,100 chars", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-16", table_cell_bold), Paragraph("Chatbot API", table_cell), Paragraph("Malayalam query on rice blast", table_cell), Paragraph("HTTP 200, fluent Malayalam response", table_cell), Paragraph("HTTP 200, length > 2,300 chars", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-17", table_cell_bold), Paragraph("Chatbot Memory", table_cell), Paragraph("2-turn contextual follow-up query", table_cell), Paragraph("Remembers tomato spots across turns", table_cell), Paragraph("Answer cites early blight context", table_cell), Paragraph("<b>PASS</b>", table_cell)],
        [Paragraph("T-18", table_cell_bold), Paragraph("TNAU Engine", table_cell), Paragraph("Prescription for Tomato Early Blight", table_cell), Paragraph("Trichoderma viride @ 2.5 kg/acre", table_cell), Paragraph("Exact TNAU dosage & method verified", table_cell), Paragraph("<b>PASS</b>", table_cell)],
    ]
    test_table = Table(test_matrix_data, colWidths=[35, 65, 115, 120, 115, 30])
    test_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), HEADER_BG),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(test_table)

    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════════════════
    # 10. REVIEW QUESTIONS AND ANSWERS (40+ VIVA QUESTIONS)
    # ═══════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("10. Viva Voce & Technical Review Preparation (40 Questions & Answers)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=PRIMARY, spaceBefore=2, spaceAfter=8))

    viva_intro = (
        "The following 40 questions and concise answers are tailored specifically for undergraduate academic review "
        "panels, external examiners, and technical viva-voce evaluations."
    )
    story.append(Paragraph(viva_intro, body_style))

    viva_qa = [
        # General & Problem Definition
        ("1. What is AgroVision AI?",
         "AgroVision AI is an intelligent agricultural mobile and web platform that combines two-stage deep learning computer vision "
         "for crop disease identification with an AI conversational assistant providing verified treatment guidelines."),
        ("2. What real-world problem does your project solve?",
         "It solves the severe shortage of agricultural extension pathologists in rural areas, preventing diagnostic delays, "
         "eliminating pesticide guesswork, and stopping yield losses of 20% to 40%."),
        ("3. Why did you choose this project?",
         "Agriculture supports over 50% of India's workforce. Farmers lose substantial income to late disease detection and misuse expensive chemicals. "
         "Applying computer vision directly addresses this socioeconomic challenge."),
        ("4. What are the key objectives of the project?",
         "To automate disease diagnosis in milliseconds, reject non-leaf images algorithmically, eliminate cross-crop disease confusion, "
         "provide authentic TNAU/ICAR treatments, and support regional languages (Tamil, Hindi, Malayalam)."),
        ("5. How does AgroVision AI differ from generic chatbots like ChatGPT?",
         "Generic chatbots do not have an integrated two-stage computer vision model, cannot reject non-leaf images with HSV chlorophyll filters, "
         "and frequently hallucinate chemical dosages. AgroVision AI uses verified TNAU research tables for all treatments."),

        # Architecture & Technologies
        ("6. What is the overall architecture of your system?",
         "It uses a client-server architecture: A Flutter mobile app communicating over REST with a FastAPI backend, executing a Two-Stage ML pipeline "
         "(MobileNetV2 crop classifier + 10 CNN disease sub-models), backed by Supabase PostgreSQL for cloud storage."),
        ("7. Why did you choose Flutter for the frontend?",
         "Flutter compiles directly to native ARM machine code, provides 60 FPS performance, supports smooth camera hardware integration, "
         "and enables a single Dart codebase for Android, iOS, and Web."),
        ("8. Why did you choose FastAPI over Flask or Django?",
         "FastAPI is built on Starlette and ASGI, offering non-blocking asynchronous concurrency, automatic OpenAPI/Swagger documentation, "
         "and native integration with Pydantic and TensorFlow."),
        ("9. What database are you using and why?",
         "Supabase (managed PostgreSQL). It provides relational integrity, foreign key constraints, built-in JWT authentication, "
         "and Row Level Security (RLS) policies to protect farmer privacy."),
        ("10. What is the role of OpenCV in the project?",
         "OpenCV handles low-latency image processing: converting color spaces to HSV for chlorophyll segmentation and computing Laplacian variance "
         "to reject blurry images before neural network inference."),

        # Machine Learning & Computer Vision
        ("11. Why do you use a Two-Stage ML pipeline instead of one single model?",
         "A single monolithic 50-class model frequently confuses diseases across crops (e.g. predicting paddy blast on wheat). "
         "A two-stage pipeline first isolates the crop, then routes to a specialized sub-model, dramatically reducing classification error."),
        ("12. What architecture is used for the crop classifier?",
         "MobileNetV2 using transfer learning. It uses depthwise separable convolutions and inverted residuals, offering 88.2% accuracy "
         "with only 3.5 million parameters and low inference latency (~60ms)."),
        ("13. Which 10 crops are currently supported?",
         "Sugarcane, Turmeric, Groundnut, Blackgram, Sunflower, Wheat, Paddy/Rice, Eggplant/Brinjal, Cotton, and Tomato."),
        ("14. How does the leaf validator detect non-leaf images?",
         "It checks chlorophyll hue boundaries in the HSV color space ($30^\circ \le H \le 90^\circ$). If green/yellow hue occupies less than 10% "
         "of the image, it is rejected with HTTP 422: 'NOT_LEAF' (e.g. asphalt, human skin, vehicles)."),
        ("15. How does the system reject blurry photographs?",
         "It computes the Laplacian convolution kernel variance ($\sigma^2$). Sharp in-focus edges produce high variance; blurry images produce "
         "variance below 45.0 and are rejected with HTTP 422: 'LOW_IMAGE_QUALITY'."),
        ("16. What is the difference between model training and model inference?",
         "Training is the offline process of optimizing network weights via backpropagation over thousands of epochs. Inference is the real-time forward pass "
         "calculating class probabilities on a newly uploaded image."),
        ("17. What do the confidence scores represent?",
         "They are the normalized softmax output probabilities ($\sigma(z)_i = \frac{e^{z_i}}{\sum e^{z_j}}$) representing the model's posterior confidence "
         "distribution over the predefined target classes."),
        ("18. What is the Crop Margin Guard and why is it needed?",
         "It requires the difference between the Top-1 and Top-2 crop probabilities to be at least 15% ($\Delta \ge 15\%$). If the margin is narrower, "
         "the image is ambiguous (e.g. wheat vs paddy grass) and the system requests a clearer photo rather than guessing."),
        ("19. What confidence thresholds are enforced?",
         "A minimum crop confidence of 65.0% and a minimum disease confidence of 50.0%. Any score below these thresholds triggers an uncertainty rejection."),
        ("20. How is disease severity determined?",
         "Severity is decoupled from raw visual confidence. It is looked up from an agronomic pathological profile in `labels.json` reflecting the virulence "
         "of the disease (e.g. systemic Downy Mildew = High, minor spots = Medium, healthy = None)."),

        # Model Auditing & Real Findings
        ("21. What defect was discovered in the Wheat disease model and how did you fix it?",
         "Keras directory flow sorting caused a 1-step alphabetical index shift (Leaf Rust mapped to Loose Smut). We diagnosed it empirically and re-aligned "
         "the class list in `model_loader.py` (`Healthy`, `Leaf Rust`, `Loose Smut`, `Crown Root Rot`), restoring accuracy from 25% to 88%."),
        ("22. What issue exists in the Sunflower disease model?",
         "The training dataset (`sunflower_wheat`) contained 6 contaminated wheat classes. We introduced a sentinel guard `_WHEAT_CONTAMINATED_CLASS` "
         "that zeroes confidence and prompts for a clearer image if a wheat class fires on sunflower."),
        ("23. What is the current limitation of the Cotton disease model?",
         "The baseline model has 29.6% accuracy due to mode collapse where Aphids and Healthy absorb other classes. We transparently documented this limitation "
         "and scheduled retraining with focal loss."),
        ("24. What normalization schemes are used for the sub-models?",
         "Some models require float32 $[0, 255]$ (e.g. MobileNetV2 with internal preprocessing), while others require normalized $[0, 1]$ ($1/255$). "
         "`preprocess_image()` handles both explicitly based on `_DISEASE_MODEL_CONFIG`."),
        ("25. Can the model run offline on a mobile phone?",
         "Yes. All Keras models were exported and quantized to TensorFlow Lite (`.tflite`), enabling local on-device inference via `tflite_flutter` "
         "without internet connectivity."),

        # Recommendations & Domain Knowledge
        ("26. Where do the fertilizer and treatment recommendations come from?",
         "Directly from Tamil Nadu Agricultural University (TNAU) Agritech Portal and Indian Council of Agricultural Research (ICAR) manuals."),
        ("27. What information is provided in a treatment recommendation?",
         "Commercial product name, active ingredient, formulation (WP/EC), exact dosage per liter or acre, application method, safety precautions (PPE), "
         "pre-harvest interval (PHI), and organic biological alternatives."),
        ("28. What is the organic alternative for Tomato Early Blight?",
         "*Trichoderma viride* (1x10^8 CFU/g) at 2.5 kg/acre or cold-pressed Neem oil at 5 ml/L foliar spray."),
        ("29. What is a Pre-Harvest Interval (PHI)?",
         "The mandatory waiting period (in days) between the last pesticide spray and safe harvesting for human consumption."),
        ("30. Does the system prescribe chemical treatments for healthy leaves?",
         "No. If the diagnosed class is 'Healthy', the system reports severity as 'None' and recommends balanced preventive nutrition (organic compost and NPK)."),

        # AI Assistant Chatbot
        ("31. Which LLM powers the AI Farmer Assistant?",
         "Google Gemini 2.0 Flash as the primary provider, with automatic failover to Groq Llama-3.3-70b-versatile and OpenAI GPT-4o-mini."),
        ("32. How is multi-turn conversation memory maintained?",
         "The backend retrieves the last 10 dialog turns from Supabase (`chat_messages` table) or session cache and appends them to the LLM prompt payload."),
        ("33. How does the chatbot know about the user's latest crop scan?",
         "When navigating from the result screen, diagnostic metadata (`Crop`, `Disease`, `Confidence`, `Severity`) is passed into the chat session as initial system context."),
        ("34. How does the chatbot handle regional Indian languages?",
         "The prompt enforces strict response generation in the user's chosen language. Gemini and Llama-3.3 natively generate fluent Tamil, Hindi, and Malayalam."),
        ("35. What happens if the AI chatbot loses internet connectivity?",
         "The Flutter app catches network socket timeouts and gracefully displays an informative error card allowing one-tap retry."),

        # Security, Database & Future Scope
        ("36. How is user authentication secured?",
         "Passwords are encrypted using BCrypt in Supabase Auth. Client requests send cryptographically signed JWT bearer tokens validated on every API call."),
        ("37. What are the database Row Level Security (RLS) policies?",
         "PostgreSQL policies enforce `auth.uid() = user_id`, meaning farmers can never read, modify, or delete another user's scan history or chat logs."),
        ("38. What are the current limitations of the project?",
         "Cotton model requires retraining; severity is a static pathological rating rather than real-time lesion segmentation; and mobile inference requires adequate daylight."),
        ("39. What future enhancements do you plan to add?",
         "YOLOv8 semantic lesion segmentation for dynamic surface-area severity calculation, local voice input/output (Speech-to-Text in Tamil), and IoT soil sensor integration."),
        ("40. Why should the review panel accept AgroVision AI as a complete, viable project?",
         "Because it is not a theoretical concept or mock UI: it features an end-to-end working Flutter mobile app, an active FastAPI backend with 11 real models, "
         "100% passed automated test suites, authentic TNAU prescriptions, and verified multi-lingual chatbot capability.")
    ]

    for q, a in viva_qa:
        story.append(Paragraph(q, q_style))
        story.append(Paragraph(a, a_style))

    story.append(PageBreak())

    # ═══════════════════════════════════════════════════════════════════════════
    # 11. REFERENCES & CONCLUSION
    # ═══════════════════════════════════════════════════════════════════════════
    story.append(Paragraph("11. Official References & Agronomic Standards", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=PRIMARY, spaceBefore=2, spaceAfter=8))

    refs = [
        "1. <b>Tamil Nadu Agricultural University (TNAU):</b> Crop Protection Guide & Agritech Portal (Diseases of Field & Horticultural Crops), Coimbatore, India.",
        "2. <b>Indian Council of Agricultural Research (ICAR):</b> ICAR-IIWBR Wheat Disease Management, ICAR-NRRI Rice Pathology Manual, and ICAR-IIHR Guidelines.",
        "3. <b>Sandler, M., et al. (2018):</b> 'MobileNetV2: Inverted Residuals and Linear Bottlenecks', IEEE Conference on Computer Vision and Pattern Recognition (CVPR).",
        "4. <b>Hughes, D. P., & Salathé, M. (2015):</b> 'An open access repository of images on plant health to enable the development of mobile disease diagnostics', PlantVillage Dataset.",
        "5. <b>FastAPI Framework:</b> Modern, Fast (High-Performance), Web Framework for Building APIs with Python 3.10+, Tiangolo, 2024.",
        "6. <b>Google DeepMind & Google Cloud:</b> Gemini 2.0 Flash API Documentation & Multi-turn Conversational Interfaces, 2026.",
        "7. <b>Supabase Documentation:</b> Open Source Firebase Alternative — PostgreSQL, Row Level Security & GoTrue Authentication, 2024."
    ]

    for r in refs:
        story.append(Paragraph(r, bullet_style))

    story.append(Spacer(1, 20))
    story.append(Paragraph("12. Conclusion", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=PRIMARY, spaceBefore=2, spaceAfter=8))

    conclusion_text = (
        "<b>AgroVision AI</b> successfully demonstrates the power of applied artificial intelligence in bridging the gap "
        "between scientific agricultural pathology and frontline farming communities. By unifying strict computer vision "
        "input validation, a two-stage hierarchical neural network pipeline, verified institutional treatment databases, "
        "and a conversational multi-lingual AI assistant, the platform provides farmers with dependable, immediate, and actionable "
        "crop health intelligence. The project stands fully tested, verified, and ready for academic review and physical demonstration."
    )
    story.append(Paragraph(conclusion_text, body_style))

    story.append(Spacer(1, 40))

    # Signature Block
    sig_data = [
        [Paragraph("<b>Candidate Signature:</b>", table_cell_bold), Paragraph("<b>Head of Department / Review Coordinator:</b>", table_cell_bold)],
        [Spacer(1, 25), Spacer(1, 25)],
        [Paragraph("Gopalakrishnan C (Student)", table_cell), Paragraph("Department of Computer Technology", table_cell)],
        [Paragraph("Kongu Engineering College", table_cell), Paragraph("Kongu Engineering College", table_cell)]
    ]
    sig_table = Table(sig_data, colWidths=[240, 240])
    sig_table.setStyle(TableStyle([
        ('LINEABOVE', (0,2), (0,2), 1, DARK_TEXT),
        ('LINEABOVE', (1,2), (1,2), 1, DARK_TEXT),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ]))
    story.append(sig_table)

    # Build the document using the NumberedCanvas
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"[SUCCESS] PDF Generated successfully at: {PDF_OUTPUT_PATH}")

if __name__ == "__main__":
    build_pdf()
