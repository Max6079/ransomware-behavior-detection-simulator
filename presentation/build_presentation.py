"""
build_presentation.py
---------------------
Builds the 12-slide PowerPoint presentation for the project:

    presentation/Ransomware_Behavior_Detection_Simulator.pptx

Design: dark cybersecurity theme, 16:9 widescreen, using the real
application screenshots from ../screenshots/.

Usage:
    pip install python-pptx
    python presentation/build_presentation.py

The group details on slide 1 (and slide 12) are blank, editable text fields.
"""

import os

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)
SCREENSHOTS = os.path.join(PROJECT_ROOT, "screenshots")
OUTPUT_FILE = os.path.join(HERE, "Ransomware_Behavior_Detection_Simulator.pptx")

DASHBOARD_IMG = os.path.join(SCREENSHOTS, "main_dashboard.png")
NORMAL_IMG = os.path.join(SCREENSHOTS, "normal_monitoring.png")
ALERT_IMG = os.path.join(SCREENSHOTS, "suspicious_alert.png")

# ---------------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------------

SLIDE_W = 13.333
SLIDE_H = 7.5
TOTAL_SLIDES = 12

FONT = "Segoe UI"
MONO = "Consolas"

BG = "0B1220"
PANEL = "111A2E"
PANEL2 = "16213A"
BORDER = "1E2A44"
TEXT = "E6EDF3"
MUTED = "8B98B8"
SOFT = "C9D4E8"

CYAN = "22D3EE"
CYAN_DARK = "0E2A3A"
GREEN = "22C55E"
GREEN_T = "4ADE80"
GREEN_BG = "0F2A22"
AMBER = "F59E0B"
AMBER_T = "FBBF24"
AMBER_BG = "2B2110"
RED = "EF4444"
RED_T = "F87171"
RED_BG = "2B1218"
BLUE = "3B82F6"
BLUE_T = "93C5FD"
BLUE_BG = "12203A"
PURPLE = "A78BFA"
PURPLE_BG = "211A3A"
ARROW = "44567A"


def rgb(hex_code):
    return RGBColor.from_string(hex_code)


# ---------------------------------------------------------------------------
# Low-level drawing helpers
# ---------------------------------------------------------------------------

def set_background(slide, color=BG):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb(color)


def set_alpha(shape, alpha_percent):
    """Make the solid fill of a shape semi-transparent (0 = clear, 100 = solid)."""
    solid_fill = shape._element.spPr.find(qn("a:solidFill"))
    srgb = solid_fill.find(qn("a:srgbClr"))
    alpha = etree.SubElement(srgb, qn("a:alpha"))
    alpha.set("val", str(int(alpha_percent * 1000)))


def add_glow(slide, x, y, size, color, alpha_percent):
    """A big soft decorative circle in the background."""
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(size), Inches(size))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.fill.background()
    shape.shadow.inherit = False
    set_alpha(shape, alpha_percent)
    return shape


def add_shape(slide, kind, x, y, w, h, fill=None, line=None, line_width=0.75, radius=None, alpha=None):
    shape = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(fill)
        if alpha is not None:
            set_alpha(shape, alpha)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(line_width)
    shape.shadow.inherit = False
    if radius is not None and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        shape.adjustments[0] = radius
    return shape


def add_rect(slide, x, y, w, h, fill, line=None, line_width=0.75, radius=None, alpha=None):
    if radius is None:
        return add_shape(slide, MSO_SHAPE.RECTANGLE, x, y, w, h, fill=fill, line=line, line_width=line_width, alpha=alpha)
    return add_shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=fill, line=line,
                     line_width=line_width, radius=radius, alpha=alpha)


def style_run(run, size, color, bold=False, font=FONT, italic=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = font
    run.font.color.rgb = rgb(color)


def prepare_frame(text_frame, anchor, margins, word_wrap=True):
    text_frame.word_wrap = word_wrap
    text_frame.vertical_anchor = anchor
    text_frame.margin_left = Inches(margins[0])
    text_frame.margin_top = Inches(margins[1])
    text_frame.margin_right = Inches(margins[2])
    text_frame.margin_bottom = Inches(margins[3])


def add_text(slide, x, y, w, h, text, size=14, color=TEXT, bold=False, font=FONT,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=None, space_after=0,
             margins=(0, 0, 0, 0)):
    """Add a text box with one style.  Newlines create new paragraphs."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    prepare_frame(frame, anchor, margins)
    for index, line in enumerate(text.split("\n")):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        if line_spacing is not None:
            paragraph.line_spacing = line_spacing
        paragraph.space_after = Pt(space_after)
        run = paragraph.add_run()
        run.text = line
        style_run(run, size, color, bold, font)
    return box


def add_rich(slide, x, y, w, h, paragraphs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
             line_spacing=None, space_after=0, margins=(0, 0, 0, 0)):
    """Add a text box whose paragraphs contain several differently styled runs.

    ``paragraphs`` is a list of paragraphs; each paragraph is a list of
    ``(text, options)`` tuples, where options may contain size, color,
    bold and font.
    """
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    prepare_frame(frame, anchor, margins)
    for index, runs in enumerate(paragraphs):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        if line_spacing is not None:
            paragraph.line_spacing = line_spacing
        paragraph.space_after = Pt(space_after)
        for text, options in runs:
            run = paragraph.add_run()
            run.text = text
            style_run(
                run,
                options.get("size", 14),
                options.get("color", TEXT),
                options.get("bold", False),
                options.get("font", FONT),
            )
    return box


def add_bullets(slide, x, y, w, h, items, size=13, color=TEXT, bullet_color=CYAN, bullet="•  ",
                space_after=8, line_spacing=1.05, anchor=MSO_ANCHOR.TOP):
    """Add a bulleted list.  An item may be a string or a (bold_part, normal_part) tuple."""
    paragraphs = []
    for item in items:
        if isinstance(item, tuple):
            lead, rest = item
            paragraphs.append([
                (bullet, {"size": size, "color": bullet_color, "bold": True}),
                (lead, {"size": size, "color": color, "bold": True}),
                (rest, {"size": size, "color": color}),
            ])
        else:
            paragraphs.append([
                (bullet, {"size": size, "color": bullet_color, "bold": True}),
                (item, {"size": size, "color": color}),
            ])
    return add_rich(slide, x, y, w, h, paragraphs, line_spacing=line_spacing,
                    space_after=space_after, anchor=anchor)


def add_card(slide, x, y, w, h, title=None, title_color=CYAN, accent=None, fill=PANEL,
             line=BORDER, title_size=15, radius=0.05):
    """Rounded panel card with an optional left accent bar and title."""
    add_rect(slide, x, y, w, h, fill=fill, line=line, radius=radius)
    if accent:
        add_rect(slide, x + 0.14, y + 0.22, 0.055, h - 0.44, fill=accent, radius=0.5)
    if title:
        add_text(slide, x + 0.34, y + 0.2, w - 0.55, 0.4, title, size=title_size,
                 color=title_color, bold=True)


def add_pill(slide, x, y, w, h, text, fill, color, size=11, bold=True, line=None):
    add_rect(slide, x, y, w, h, fill=fill, line=line, radius=0.5)
    add_text(slide, x, y, w, h, text, size=size, color=color, bold=bold,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def add_picture(slide, path, x, y, w, frame_color=CYAN):
    """Add a screenshot with a thin coloured frame around it."""
    pic = slide.shapes.add_picture(path, Inches(x), Inches(y), width=Inches(w))
    height = pic.height / 914400.0
    frame = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x - 0.035), Inches(y - 0.035),
                                   Inches(w + 0.07), Inches(height + 0.07))
    frame.fill.background()
    frame.line.color.rgb = rgb(frame_color)
    frame.line.width = Pt(1.25)
    frame.shadow.inherit = False
    # Move the frame just behind the picture.
    sp_tree = slide.shapes._spTree
    sp_tree.remove(frame._element)
    sp_tree.insert(list(sp_tree).index(pic._element), frame._element)
    return pic, height


# ---------------------------------------------------------------------------
# Common slide templates
# ---------------------------------------------------------------------------

def new_slide(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank layout
    set_background(slide)
    return slide


def add_footer(slide, number):
    add_rect(slide, 0.6, 7.04, 12.13, 0.012, fill=BORDER)
    add_text(slide, 0.6, 7.1, 8.0, 0.25,
             "Ransomware Behavior Detection Simulator  •  College Mini-Project",
             size=9, color=MUTED)
    add_text(slide, 10.9, 7.1, 1.83, 0.25, "{:02d} / {:02d}".format(number, TOTAL_SLIDES),
             size=9, color=MUTED, align=PP_ALIGN.RIGHT)


def content_slide(prs, number, kicker, title):
    slide = new_slide(prs)
    add_glow(slide, 10.6, -1.9, 4.9, CYAN, 8)
    add_glow(slide, -2.1, 5.0, 4.8, BLUE, 11)
    add_rect(slide, 0, 0, SLIDE_W, 0.06, fill=CYAN)
    add_text(slide, 0.62, 0.36, 9.5, 0.3, kicker, size=11, color=CYAN, bold=True)
    add_text(slide, 0.6, 0.66, 11.9, 0.7, title, size=28, color=TEXT, bold=True)
    add_footer(slide, number)
    return slide


# ---------------------------------------------------------------------------
# Slide 1 - Title
# ---------------------------------------------------------------------------

def slide_title(prs):
    slide = new_slide(prs)
    add_glow(slide, 9.4, -2.3, 5.8, CYAN, 10)
    add_glow(slide, -2.4, 4.6, 5.4, BLUE, 12)
    add_rect(slide, 0, 0, SLIDE_W, 0.06, fill=CYAN)

    add_text(slide, 0.62, 0.62, 6.6, 0.3, "COLLEGE MINI-PROJECT  •  CYBER SECURITY",
             size=11.5, color=CYAN, bold=True)
    add_text(slide, 0.58, 1.0, 6.6, 1.5, "Ransomware Behavior\nDetection Simulator",
             size=38, color=TEXT, bold=True, line_spacing=0.95)
    add_text(slide, 0.62, 2.68, 6.35, 0.9,
             "A beginner-friendly simulator that detects suspicious bursts of file "
             "modifications — safely, with Python, Tkinter and Watchdog.",
             size=15, color=SOFT, line_spacing=1.1)

    # Detection rule strip
    add_rect(slide, 0.6, 3.74, 6.3, 0.58, fill=BLUE_BG, line="1C355C", radius=0.25)
    add_rect(slide, 0.74, 3.88, 0.06, 0.3, fill=CYAN, radius=0.5)
    add_rich(slide, 0.95, 3.74, 5.85, 0.58, [[
        ("DETECTION RULE   ", {"size": 10, "color": BLUE_T, "bold": True}),
        ("10+ modifications in 5 seconds  →  alert", {"size": 14, "color": TEXT, "bold": True}),
    ]], anchor=MSO_ANCHOR.MIDDLE)

    # Editable group details card
    add_rect(slide, 0.6, 4.55, 6.3, 2.15, fill=PANEL, line=BORDER, radius=0.05)
    add_rect(slide, 0.74, 4.77, 0.055, 1.71, fill=AMBER, radius=0.5)
    add_rich(slide, 0.95, 4.72, 5.8, 0.3, [[
        ("GROUP DETAILS", {"size": 11.5, "color": AMBER, "bold": True}),
        ("   (edit these fields with your details)", {"size": 9.5, "color": MUTED}),
    ]])
    add_text(slide, 0.95, 5.1, 5.8, 1.5,
             "Group No.:  __________\n"
             "Student 1:  ______________________    Roll No.:  ________\n"
             "Student 2:  ______________________    Roll No.:  ________\n"
             "Student 3:  ______________________    Roll No.:  ________\n"
             "Course / Division:  ______________    Guide:  ____________",
             size=12, color=TEXT, line_spacing=1.28)

    # Dashboard screenshot
    add_picture(slide, DASHBOARD_IMG, 7.25, 1.15, 5.45, frame_color=CYAN)
    add_text(slide, 7.25, 4.82, 5.45, 0.3,
             "Actual application dashboard (monitoring stopped)",
             size=10, color=MUTED)

    # At a glance card
    add_rect(slide, 7.25, 5.25, 5.45, 1.45, fill=PANEL, line=BORDER, radius=0.06)
    add_text(slide, 7.45, 5.37, 5.0, 0.3, "AT A GLANCE", size=10, color=CYAN, bold=True)
    add_bullets(slide, 7.45, 5.68, 5.1, 0.95, [
        "One folder watched, every alert explained",
        "Harmless simulation: plain text and dummy files only",
        "Source code, automated tests and Windows .exe included",
    ], size=10.5, color=SOFT, bullet_color=CYAN, space_after=3, line_spacing=1.0)

    add_footer(slide, 1)


# ---------------------------------------------------------------------------
# Slide 2 - Topic overview and importance
# ---------------------------------------------------------------------------

def slide_overview(prs):
    slide = content_slide(prs, 2, "01  •  INTRODUCTION", "Topic Overview & Why It Matters")

    # Left top card
    add_card(slide, 0.6, 1.65, 5.95, 2.42, "What is ransomware?", title_color=RED_T, accent=RED)
    add_bullets(slide, 0.95, 2.2, 5.4, 1.75, [
        "Malicious software that blocks access to files or systems — often by encrypting files.",
        "Demands a payment (ransom) to restore access.",
        "A typical attack touches many files in a very short time.",
    ], size=12.5, color=SOFT, bullet_color=RED_T, space_after=7)

    # Left bottom card
    add_card(slide, 0.6, 4.23, 5.95, 2.42, "What is behaviour-based detection?",
             title_color=GREEN_T, accent=GREEN)
    add_bullets(slide, 0.95, 4.78, 5.4, 1.75, [
        "Watches what files and programs DO, not what they look like.",
        "Uses rules such as: many files modified within a few seconds.",
        "Can notice unusual activity even when the malware itself is new.",
    ], size=12.5, color=SOFT, bullet_color=GREEN_T, space_after=7)

    # Right card
    add_card(slide, 6.78, 1.65, 5.95, 5.0, "Why this topic is important", title_color=AMBER_T, accent=AMBER)
    add_bullets(slide, 7.12, 2.22, 5.35, 3.3, [
        "Ransomware is a major real-world threat to individuals, companies and public services.",
        "Attackers change their code often, so tools that only recognise known signatures can miss new attacks.",
        "Fast, unusual file activity is a visible clue — even when the attacker is unknown.",
        "Understanding detection logic helps us design safer software and respond faster.",
        "This project shows the idea safely: no real ransomware and no encrypted personal files.",
    ], size=13, color=SOFT, bullet_color=AMBER_T, space_after=11)

    add_rect(slide, 7.12, 5.72, 5.3, 0.66, fill=PANEL2, line="263A5C", radius=0.18)
    add_rect(slide, 7.24, 5.84, 0.055, 0.42, fill=CYAN, radius=0.5)
    add_rich(slide, 7.42, 5.72, 4.9, 0.66, [[
        ("Key idea:  ", {"size": 13, "color": CYAN, "bold": True}),
        ("watch the behaviour, not the file.", {"size": 13, "color": TEXT, "bold": True}),
    ]], anchor=MSO_ANCHOR.MIDDLE)


# ---------------------------------------------------------------------------
# Slide 3 - Problem identification
# ---------------------------------------------------------------------------

def slide_problem(prs):
    slide = content_slide(prs, 3, "02  •  PROBLEM IDENTIFICATION", "The Problem We Want to Solve")

    # Statement card
    add_rect(slide, 0.6, 1.62, 12.13, 0.9, fill=RED_BG, line="5A2028", radius=0.08)
    add_rect(slide, 0.76, 1.8, 0.06, 0.54, fill=RED, radius=0.5)
    add_text(slide, 0.98, 1.62, 11.55, 0.9,
             "Ransomware acts in seconds, but students cannot safely run real ransomware to learn how detection works.",
             size=16.5, color=TEXT, bold=True, anchor=MSO_ANCHOR.MIDDLE)

    problems = [
        ("01", "New malware is hard to recognise",
         "Signature-based tools look for known patterns. New or modified ransomware may not match any signature yet.",
         RED, RED_T),
        ("02", "Attacks are fast",
         "Dozens of files can be changed within seconds. Slow manual checks cannot keep up with that speed.",
         AMBER, AMBER_T),
        ("03", "Unsafe to practise",
         "Running real ransomware to study it would damage files and systems, so it cannot be done in a classroom lab.",
         PURPLE, PURPLE),
        ("04", "Security tools are black boxes",
         "Commercial antivirus and EDR products are complex and do not show a beginner how the detection decision is made.",
         BLUE, BLUE_T),
    ]
    positions = [(0.6, 2.72), (6.78, 2.72), (0.6, 4.57), (6.78, 4.57)]
    for (number, title, body, color, text_color), (x, y) in zip(problems, positions):
        add_rect(slide, x, y, 5.95, 1.7, fill=PANEL, line=BORDER, radius=0.06)
        add_rect(slide, x + 0.22, y + 0.24, 0.5, 0.5, fill=PANEL2, line=color, line_width=1.0, radius=0.22)
        add_text(slide, x + 0.22, y + 0.24, 0.5, 0.5, number, size=13, color=text_color, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, x + 0.88, y + 0.24, 4.85, 0.42, title, size=15.5, color=text_color, bold=True,
                 anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, x + 0.88, y + 0.76, 4.85, 0.8, body, size=12, color=SOFT, line_spacing=1.05)

    # Need line
    add_rect(slide, 0.6, 6.42, 12.13, 0.46, fill=BLUE_BG, line="1C355C", radius=0.25)
    add_rich(slide, 0.8, 6.42, 11.8, 0.46, [[
        ("Need:  ", {"size": 12.5, "color": CYAN, "bold": True}),
        ("a small, safe and transparent tool that demonstrates behaviour-based detection step by step.",
         {"size": 12.5, "color": TEXT, "bold": True}),
    ]], anchor=MSO_ANCHOR.MIDDLE)


# ---------------------------------------------------------------------------
# Slide 4 - Aim and objectives
# ---------------------------------------------------------------------------

def slide_aim(prs):
    slide = content_slide(prs, 4, "03  •  AIM & OBJECTIVES", "Aim and Objectives")

    # Aim card
    add_card(slide, 0.6, 1.65, 5.3, 5.0, "Aim", title_color=CYAN, accent=CYAN)
    add_text(slide, 0.98, 2.32, 4.62, 2.4,
             "To build a simple, safe and beginner-friendly simulator that detects suspicious "
             "file modification behaviour and clearly explains every alert it raises.",
             size=17, color=TEXT, line_spacing=1.16)
    add_text(slide, 0.98, 4.72, 4.6, 0.3, "Guided by four ideas", size=10.5, color=MUTED, bold=True)
    for index, (label, color, fill) in enumerate([
        ("Safe", GREEN_T, GREEN_BG),
        ("Simple", CYAN, CYAN_DARK),
        ("Explainable", AMBER_T, AMBER_BG),
        ("Tested", PURPLE, PURPLE_BG),
    ]):
        add_pill(slide, 0.98 + index * 1.17, 5.1, 1.07, 0.38, label, fill, color, size=10.5)

    # Objectives card
    add_card(slide, 6.15, 1.65, 6.58, 5.0, "Objectives", title_color=GREEN_T, accent=GREEN)
    objectives = [
        "Monitor a dedicated folder with the Watchdog library.",
        "Apply the rule: 10 or more modifications in 5 seconds → alert.",
        "Simulate ransomware-like activity harmlessly on about 50 dummy files.",
        "Show live activity, counters, security status and an explained alert.",
        "Save every monitoring session as a JSON activity log.",
        "Verify the logic with automated tests and package it as a Windows .exe.",
    ]
    for index, text in enumerate(objectives):
        y = 2.32 + index * 0.68
        add_shape(slide, MSO_SHAPE.OVAL, 6.5, y + 0.02, 0.36, 0.36, fill=PANEL2, line="2A3B5C", line_width=0.75)
        add_text(slide, 6.5, y + 0.02, 0.36, 0.36, str(index + 1), size=11.5, color=CYAN, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, 7.0, y - 0.02, 5.55, 0.6, text, size=12.5, color=SOFT, line_spacing=1.02)


# ---------------------------------------------------------------------------
# Slide 5 - Existing methods and limitations
# ---------------------------------------------------------------------------

def slide_existing(prs):
    slide = content_slide(prs, 5, "04  •  BACKGROUND", "Existing Methods and Their Limitations")

    add_text(slide, 0.9, 1.55, 3.2, 0.28, "METHOD", size=10, color=MUTED, bold=True)
    add_text(slide, 4.2, 1.55, 3.9, 0.28, "HOW IT WORKS", size=10, color=MUTED, bold=True)
    add_text(slide, 8.3, 1.55, 4.2, 0.28, "LIMITATION", size=10, color=MUTED, bold=True)

    rows = [
        ("Signature-based detection", CYAN,
         "Compares files with a database of known malware patterns.",
         "Misses new or modified ransomware that has no known signature yet."),
        ("Behaviour-based / EDR", GREEN_T,
         "Watches actions such as mass file changes or encryption-like behaviour.",
         "Powerful, but complex, costly and usually closed-source."),
        ("Machine learning detection", PURPLE,
         "Learns patterns from large datasets of malicious and normal behaviour.",
         "Needs lots of data and training; decisions are hard to explain."),
        ("Honeypot / canary files", AMBER_T,
         "Decoy files reveal an attack when they are touched or encrypted.",
         "Only notices an attack that touches the decoy files."),
        ("Sandboxing", BLUE_T,
         "Runs a suspicious file in an isolated environment and observes it.",
         "Heavy setup; not real-time on the user's own files."),
    ]
    for index, (method, color, how, limit) in enumerate(rows):
        y = 1.9 + index * 0.9
        add_rect(slide, 0.6, y, 12.13, 0.8, fill=PANEL, line=BORDER, radius=0.08)
        add_rect(slide, 0.72, y + 0.17, 0.055, 0.46, fill=color, radius=0.5)
        add_text(slide, 0.9, y + 0.08, 3.2, 0.64, method, size=13.5, color=color, bold=True,
                 anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, 4.2, y + 0.08, 3.9, 0.64, how, size=11.5, color=SOFT, anchor=MSO_ANCHOR.MIDDLE,
                 line_spacing=1.0)
        add_text(slide, 8.3, y + 0.08, 4.25, 0.64, limit, size=11.5, color=RED_T, anchor=MSO_ANCHOR.MIDDLE,
                 line_spacing=1.0)

    add_rect(slide, 0.6, 6.48, 12.13, 0.42, fill=GREEN_BG, line="1B4A35", radius=0.25)
    add_rich(slide, 0.82, 6.48, 11.7, 0.42, [[
        ("Our project:  ", {"size": 12, "color": GREEN_T, "bold": True}),
        ("one transparent behaviour-based rule that a beginner can read, test and explain.",
         {"size": 12, "color": TEXT, "bold": True}),
    ]], anchor=MSO_ANCHOR.MIDDLE)


# ---------------------------------------------------------------------------
# Slide 6 - Proposed solution
# ---------------------------------------------------------------------------

def slide_solution(prs):
    slide = content_slide(prs, 6, "05  •  PROPOSED SOLUTION", "Proposed Solution: How It Works")

    steps = [
        ("01", "Watch", "monitor.py", AMBER_T,
         "Watchdog observes the dedicated test_files/ folder and reports every file event."),
        ("02", "Collect", "main.py + queue", GREEN_T,
         "Events are placed in a thread-safe queue and read by the GUI every 100 ms."),
        ("03", "Count", "detector.py", CYAN,
         "Only Modified events enter the rolling 5-second window. 10 or more → alert."),
        ("04", "Alert", "main.py", RED_T,
         "Red banner explains the alert, status turns SUSPICIOUS, JSON log is saved."),
    ]
    card_w = 2.72
    for index, (number, title, file_tag, color, body) in enumerate(steps):
        x = 0.6 + index * (card_w + 0.4)
        add_rect(slide, x, 1.65, card_w, 2.35, fill=PANEL, line=BORDER, radius=0.06)
        add_rect(slide, x + 0.2, 1.85, 0.5, 0.3, fill=PANEL2, line=color, line_width=0.9, radius=0.3)
        add_text(slide, x + 0.2, 1.85, 0.5, 0.3, number, size=10.5, color=color, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, x + 0.8, 1.85, 1.7, 0.3, "STEP " + str(index + 1), size=9.5, color=MUTED, bold=True,
                 anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, x + 0.2, 2.25, card_w - 0.4, 0.38, title, size=18, color=TEXT, bold=True)
        add_text(slide, x + 0.2, 2.66, card_w - 0.4, 0.28, file_tag, size=10, color=color, bold=True, font=MONO)
        add_text(slide, x + 0.2, 3.0, card_w - 0.36, 0.9, body, size=11.5, color=SOFT, line_spacing=1.05)
        if index < 3:
            add_shape(slide, MSO_SHAPE.RIGHT_ARROW, x + card_w + 0.07, 2.58, 0.26, 0.36, fill=CYAN)

    # Bottom cards
    add_card(slide, 0.6, 4.2, 5.95, 2.0, "Harmless simulation", title_color=AMBER_T, accent=AMBER,
             title_size=14)
    add_bullets(slide, 0.95, 4.7, 5.4, 1.35, [
        "Creates 50 dummy text files: document_01.txt … document_50.txt.",
        "Overwrites each file's text twice, then renames 10 files to .locked.",
        "Plain text only — Open Test Folder shows the real files in Explorer.",
    ], size=11.5, color=SOFT, bullet_color=AMBER_T, space_after=5, line_spacing=1.02)

    add_card(slide, 6.78, 4.2, 5.95, 2.0, "Built-in safety", title_color=GREEN_T, accent=GREEN,
             title_size=14)
    add_bullets(slide, 7.12, 4.7, 5.4, 1.35, [
        "Fresh test_files/ on launch; deleted automatically on close.",
        "Only test_files/ is used; safe_path() refuses every other path.",
        "Repeatable: each simulation starts with a clean detection window.",
    ], size=11.5, color=SOFT, bullet_color=GREEN_T, space_after=5, line_spacing=1.02)

    add_rect(slide, 0.6, 6.36, 12.13, 0.5, fill=BLUE_BG, line="1C355C", radius=0.25)
    add_rich(slide, 0.82, 6.36, 11.7, 0.5, [[
        ("Detection rule:  ", {"size": 12.5, "color": CYAN, "bold": True}),
        ("10 or more Modified events within 5 seconds  →  suspicious activity alert.",
         {"size": 12.5, "color": TEXT, "bold": True}),
    ]], anchor=MSO_ANCHOR.MIDDLE)


# ---------------------------------------------------------------------------
# Slide 7 - Technologies and libraries
# ---------------------------------------------------------------------------

def slide_technologies(prs):
    slide = content_slide(prs, 7, "06  •  TECHNOLOGIES & LIBRARIES", "Technologies and Libraries")

    cards = [
        ("Py", CYAN, CYAN_DARK, "Python 3.11+",
         "Main language. Standard library: tkinter, json, queue, threading, time."),
        ("Tk", BLUE_T, BLUE_BG, "Tkinter + ttk",
         "One dark dashboard: buttons, cards, table, progress bar and alert banner."),
        ("Wd", AMBER_T, AMBER_BG, "Watchdog",
         "Reports real file system events: created, modified, deleted and renamed."),
        ("{}", GREEN_T, GREEN_BG, "JSON",
         "Stores every session's events and alerts in readable log files."),
        ("EXE", RED_T, RED_BG, "PyInstaller",
         "Builds one console-free Windows executable: RansomwareSimulator.exe."),
        ("OK", GREEN_T, GREEN_BG, "pytest",
         "35 automated tests for the rule, simulator, monitor and end-to-end flow."),
        ("P", PURPLE, PURPLE_BG, "python-pptx",
         "Generates this dark-themed 12-slide presentation from a Python script."),
        ("CI", CYAN, CYAN_DARK, "GitHub Actions",
         "Optional Windows runner that rebuilds the .exe and uploads it as an artifact."),
    ]
    card_w, card_h = 2.88, 2.42
    for index, (monogram, color, tint, name, body) in enumerate(cards):
        column = index % 4
        row = index // 4
        x = 0.6 + column * (card_w + 0.2)
        y = 1.65 + row * 2.58
        add_rect(slide, x, y, card_w, card_h, fill=PANEL, line=BORDER, radius=0.06)
        add_rect(slide, x + 0.22, y + 0.22, 0.62, 0.62, fill=tint, line=color, line_width=1.0, radius=0.22)
        add_text(slide, x + 0.22, y + 0.22, 0.62, 0.62, monogram, size=16 if len(monogram) < 3 else 12.5,
                 color=color, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        add_text(slide, x + 0.22, y + 0.98, card_w - 0.4, 0.34, name, size=15.5, color=TEXT, bold=True)
        add_text(slide, x + 0.22, y + 1.36, card_w - 0.4, 0.95, body, size=11, color=SOFT, line_spacing=1.05)


# ---------------------------------------------------------------------------
# Slide 8 - Architecture and flowchart
# ---------------------------------------------------------------------------

def slide_design(prs):
    slide = content_slide(prs, 8, "07  •  SYSTEM DESIGN", "Architecture and Flowchart")

    # ---------------- Architecture panel (left) ----------------
    add_rect(slide, 0.6, 1.6, 6.05, 5.24, fill=PANEL, line=BORDER, radius=0.04)
    add_text(slide, 0.85, 1.74, 5.5, 0.3, "Architecture", size=14.5, color=CYAN, bold=True)

    def arch_box(x, y, w, h, title, subtitle, color):
        add_rect(slide, x, y, w, h, fill=PANEL2, line=color, line_width=1.1, radius=0.12)
        add_text(slide, x + 0.05, y + 0.07, w - 0.1, 0.26, title, size=11.5, color=color, bold=True,
                 align=PP_ALIGN.CENTER)
        add_text(slide, x + 0.07, y + 0.33, w - 0.14, h - 0.38, subtitle, size=8.8, color=SOFT,
                 align=PP_ALIGN.CENTER, line_spacing=0.98)

    # main.py box
    add_rect(slide, 1.25, 2.16, 4.75, 0.58, fill=CYAN_DARK, line=CYAN, line_width=1.2, radius=0.14)
    add_text(slide, 1.25, 2.16, 4.75, 0.58, "main.py  —  Tkinter dashboard  •  queue  •  JSON log",
             size=11, color=TEXT, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

    arch_box(0.82, 3.36, 1.72, 0.98, "simulator.py", "harmless dummy\ntext activity", AMBER_T)
    arch_box(2.77, 3.36, 1.72, 0.98, "monitor.py", "Watchdog observer\n(background thread)", GREEN_T)
    arch_box(4.72, 3.36, 1.72, 0.98, "detector.py", "rolling 5-second window;\n10+ → alert", CYAN)

    # test_files box
    add_rect(slide, 1.35, 5.02, 4.65, 0.52, fill=PANEL2, line="3B4B6B", line_width=1.0, radius=0.14)
    add_text(slide, 1.35, 5.02, 4.65, 0.52, "test_files/  —  dedicated folder with dummy files",
             size=10.5, color=TEXT, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

    # Arrows and labels
    def down_arrow(cx, y, h, label=None, label_color=MUTED, label_w=1.1, label_dx=0.14):
        add_shape(slide, MSO_SHAPE.DOWN_ARROW, cx - 0.1, y, 0.2, h, fill=ARROW)
        if label:
            add_text(slide, cx + label_dx, y + (h - 0.2) / 2 - 0.02, label_w, 0.22, label,
                     size=8.5, color=label_color)

    def up_arrow(cx, y, h, label=None, label_color=MUTED, label_w=1.1, label_dx=0.14):
        add_shape(slide, MSO_SHAPE.UP_ARROW, cx - 0.1, y, 0.2, h, fill=ARROW)
        if label:
            add_text(slide, cx + label_dx, y + (h - 0.2) / 2 - 0.02, label_w, 0.22, label,
                     size=8.5, color=label_color)

    down_arrow(1.68, 2.78, 0.52, "starts")
    down_arrow(3.63, 2.78, 0.52, "starts")
    down_arrow(5.58, 2.78, 0.52, "Modified events")
    up_arrow(4.25, 2.78, 0.52, "events via queue", label_color=GREEN_T, label_w=1.25)
    down_arrow(1.68, 4.4, 0.56, "writes / renames", label_w=1.25)
    down_arrow(3.63, 4.4, 0.56, "watches")

    add_text(slide, 0.85, 5.72, 5.6, 0.9,
             "simulator.py and monitor.py work on test_files/ (created on launch, deleted on close). "
             "monitor.py sends events to main.py through the queue; main.py passes each Modified "
             "timestamp to detector.py and shows the alert when one is reported.",
             size=9.3, color=MUTED, line_spacing=1.05)

    # ---------------- Flowchart panel (right) ----------------
    add_rect(slide, 6.85, 1.6, 5.88, 5.24, fill=PANEL, line=BORDER, radius=0.04)
    add_text(slide, 7.1, 1.74, 5.5, 0.3, "Flowchart: what happens to each file event",
             size=14.5, color=GREEN_T, bold=True)

    flow_x, flow_w = 7.15, 3.55
    cx = flow_x + flow_w / 2

    def flow_box(y, h, text, fill, line, text_color, size=9.5, bold=True):
        add_rect(slide, flow_x, y, flow_w, h, fill=fill, line=line, line_width=1.0, radius=0.16)
        add_text(slide, flow_x + 0.08, y, flow_w - 0.16, h, text, size=size, color=text_color, bold=bold,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line_spacing=0.98)

    def flow_arrow(y, h=0.12):
        add_shape(slide, MSO_SHAPE.DOWN_ARROW, cx - 0.08, y, 0.16, h, fill=ARROW)

    def side_branch(box_y, text):
        add_shape(slide, MSO_SHAPE.RIGHT_ARROW, flow_x + flow_w + 0.03, box_y + 0.11, 0.3, 0.14, fill=ARROW)
        add_rect(slide, 11.05, box_y, 1.48, 0.36, fill=PANEL2, line="2A3B5C", radius=0.2)
        add_text(slide, 11.07, box_y, 1.44, 0.36, text, size=8.3, color=MUTED, bold=True,
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

    add_pill(slide, cx - 0.85, 2.16, 1.7, 0.3, "Start", GREEN_BG, GREEN_T, size=10, line=GREEN)
    flow_arrow(2.48, 0.13)
    flow_box(2.63, 0.34, "File event arrives from Watchdog", PANEL2, "2A3B5C", TEXT)
    flow_arrow(2.99, 0.13)
    flow_box(3.14, 0.34, "Add event to live log and JSON log", PANEL2, "2A3B5C", TEXT)
    flow_arrow(3.50, 0.13)
    flow_box(3.65, 0.36, "Event type = Modified?", BLUE_BG, BLUE, BLUE_T)
    side_branch(3.65, "No → log only")
    flow_arrow(4.03, 0.13)
    flow_box(4.18, 0.36, "Add timestamp; remove entries older than 5 s", PANEL2, "2A3B5C", TEXT)
    flow_arrow(4.56, 0.13)
    flow_box(4.71, 0.36, "10 or more modifications in the window?", BLUE_BG, BLUE, BLUE_T)
    side_branch(4.71, "No → status NORMAL")
    flow_arrow(5.09, 0.13)
    flow_box(5.24, 0.4, "ALERT: show red banner, update peak count", RED_BG, RED, "FCA5A5")
    flow_arrow(5.66, 0.13)
    flow_box(5.81, 0.5, "Window drops below 10 → re-arm detector, status NORMAL, last alert stays visible",
             GREEN_BG, GREEN, GREEN_T, size=8.8)
    add_text(slide, flow_x, 6.4, flow_w, 0.3, "Then the detector waits for the next file event.",
             size=8.5, color=MUTED, align=PP_ALIGN.CENTER)


# ---------------------------------------------------------------------------
# Slide 9 - Screenshots and sample output
# ---------------------------------------------------------------------------

def slide_results(prs):
    slide = content_slide(prs, 9, "08  •  RESULTS & DEMONSTRATION", "Actual Application Screenshots and Sample Output")

    # Alert screenshot (left, large)
    _, alert_h = add_picture(slide, ALERT_IMG, 0.6, 1.62, 6.5, frame_color=RED)
    add_text(slide, 0.6, 1.62 + alert_h + 0.12, 6.5, 0.3,
             "Suspicious activity alert — 268 modifications in the 5-second window, status SUSPICIOUS",
             size=10.5, color=TEXT, bold=True)
    add_text(slide, 0.6, 1.62 + alert_h + 0.42, 6.5, 0.3,
             "Genuine screenshot of the running app after clicking Simulate Ransomware.",
             size=9.8, color=MUTED)

    # Normal monitoring screenshot (right, top)
    _, normal_h = add_picture(slide, NORMAL_IMG, 7.3, 1.62, 5.43, frame_color=GREEN)
    add_text(slide, 7.3, 1.62 + normal_h + 0.08, 5.43, 0.3,
             "Normal file monitoring — 4 modifications, status NORMAL, no alert.",
             size=10, color=MUTED)

    # Sample output card (right, bottom)
    card_y = 1.62 + normal_h + 0.46
    card_h = 6.86 - card_y
    add_rect(slide, 7.3, card_y, 5.43, card_h, fill=PANEL, line=BORDER, radius=0.07)
    add_rect(slide, 7.44, card_y + 0.16, 0.05, card_h - 0.32, fill=CYAN, radius=0.5)
    add_text(slide, 7.62, card_y + 0.1, 5.0, 0.26, "SAMPLE OUTPUT", size=9.5, color=CYAN, bold=True)
    add_text(slide, 7.62, card_y + 0.36, 4.98, 0.56,
             "“Suspicious activity detected because 268 file modifications occurred within 5 seconds. "
             "This is significantly higher than the configured threshold of 10 modifications.”",
             size=9.8, color=TEXT, line_spacing=1.0)
    add_text(slide, 7.62, card_y + card_h - 0.36, 5.0, 0.28,
             '"count_at_trigger": 10,  "modifications_in_window": 268',
             size=9.2, color=AMBER_T, bold=True, font=MONO)


# ---------------------------------------------------------------------------
# Slide 10 - Advantages and limitations
# ---------------------------------------------------------------------------

def slide_evaluation(prs):
    slide = content_slide(prs, 10, "09  •  EVALUATION", "Advantages and Limitations")

    add_card(slide, 0.6, 1.65, 5.95, 4.55, "Advantages", title_color=GREEN_T, accent=GREEN)
    add_bullets(slide, 0.98, 2.25, 5.35, 3.7, [
        "Simple, readable rule that is easy to explain and verify.",
        "Safe: no real encryption; only dummy files inside test_files/.",
        "Uses real file system events from Watchdog, not fake numbers.",
        "Every alert explains the count, the window and the threshold.",
        "Sessions are saved as human-readable JSON logs.",
        "Fresh test_files/ on launch; Open Test Folder shows the real files; deleted on close.",
        "Repeatable demo; runs from source or as a single Windows .exe.",
    ], size=13, color=SOFT, bullet_color=GREEN_T, space_after=11, line_spacing=1.03)

    add_card(slide, 6.78, 1.65, 5.95, 4.55, "Limitations", title_color=RED_T, accent=RED)
    add_bullets(slide, 7.15, 2.25, 5.35, 3.7, [
        "Fixed rule (10 modifications in 5 seconds) — a demo rule, not a standard.",
        "Counts events, not unique files; one save can produce several events.",
        "Legitimate bulk changes (backup, sync, installer) also trigger alerts.",
        "Does not identify which program changed the files.",
        "Monitors one folder, non-recursively; cannot block or recover files.",
        "Not a complete antivirus or endpoint detection system.",
    ], size=13, color=SOFT, bullet_color=RED_T, space_after=11, line_spacing=1.03)

    add_rect(slide, 0.6, 6.38, 12.13, 0.48, fill=AMBER_BG, line="4A3A18", radius=0.25)
    add_rich(slide, 0.82, 6.38, 11.7, 0.48, [[
        ("Best use:  ", {"size": 12, "color": AMBER_T, "bold": True}),
        ("learning and demonstrating the core idea of behaviour-based detection — not replacing antivirus software.",
         {"size": 12, "color": TEXT, "bold": True}),
    ]], anchor=MSO_ANCHOR.MIDDLE)


# ---------------------------------------------------------------------------
# Slide 11 - Summary, learning outcomes and references
# ---------------------------------------------------------------------------

def slide_summary(prs):
    slide = content_slide(prs, 11, "10  •  CONCLUSION", "Summary, Learning Outcomes and References")

    add_card(slide, 0.6, 1.65, 6.0, 2.05, "Summary", title_color=CYAN, accent=CYAN, title_size=14)
    add_text(slide, 0.95, 2.12, 5.4, 1.45,
             "The simulator turns one observable behaviour — a burst of file modifications — into a "
             "clear, explainable alert. A fresh test folder (created on launch, deleted on close), real "
             "Watchdog events, a rolling 5-second window and a harmless simulator make the idea easy to "
             "demonstrate without any risk to real files.",
             size=12, color=SOFT, line_spacing=1.08)

    add_card(slide, 0.6, 3.85, 6.0, 2.95, "Learning outcomes", title_color=GREEN_T, accent=GREEN, title_size=14)
    add_bullets(slide, 0.95, 4.36, 5.4, 2.3, [
        "Handling real file system events with Watchdog.",
        "Designing a rolling time-window rule and testing its edge cases.",
        "Keeping a Tkinter GUI responsive with a thread-safe queue.",
        "Writing automated tests for logic, safety and integration.",
        "Packaging a Python app as a Windows executable.",
        "Explaining technical decisions clearly in a presentation and viva.",
    ], size=11.8, color=SOFT, bullet_color=GREEN_T, space_after=6, line_spacing=1.0)

    add_card(slide, 6.78, 1.65, 5.95, 5.15, "References", title_color=AMBER_T, accent=AMBER, title_size=14)
    references = [
        ("Python documentation", "docs.python.org/3"),
        ("Watchdog documentation", "python-watchdog.readthedocs.io"),
        ("tkinter / ttk documentation", "docs.python.org/3/library/tkinter.html"),
        ("PyInstaller manual", "pyinstaller.org/en/stable"),
        ("python-pptx documentation", "python-pptx.readthedocs.io"),
        ("pytest documentation", "docs.pytest.org"),
        ("MITRE ATT&CK — Data Encrypted for Impact (T1486)", "attack.mitre.org/techniques/T1486"),
        ("CISA — StopRansomware Guide", "cisa.gov/stopransomware"),
    ]
    paragraphs = []
    for index, (label, url) in enumerate(references, start=1):
        paragraphs.append([
            (str(index) + ".  ", {"size": 11.5, "color": AMBER_T, "bold": True}),
            (label + "  ", {"size": 11.5, "color": TEXT, "bold": True}),
            ("— " + url, {"size": 10.5, "color": CYAN}),
        ])
    add_rich(slide, 7.12, 2.22, 5.4, 4.3, paragraphs, line_spacing=1.05, space_after=9)


# ---------------------------------------------------------------------------
# Slide 12 - Thank you
# ---------------------------------------------------------------------------

def slide_thanks(prs):
    slide = new_slide(prs)
    add_glow(slide, 8.9, -2.4, 6.2, CYAN, 11)
    add_glow(slide, -2.5, 4.4, 5.6, BLUE, 13)
    add_rect(slide, 0, 0, SLIDE_W, 0.06, fill=CYAN)

    add_text(slide, 0.6, 1.55, 12.13, 1.2, "Thank You!", size=60, color=TEXT, bold=True,
             align=PP_ALIGN.CENTER)
    add_rect(slide, 5.87, 2.95, 1.6, 0.07, fill=CYAN, radius=0.5)
    add_text(slide, 0.6, 3.25, 12.13, 0.5, "Questions & Answers", size=24, color=CYAN, bold=True,
             align=PP_ALIGN.CENTER)
    add_text(slide, 1.2, 3.95, 10.93, 0.4,
             "Ransomware Behavior Detection Simulator  —  a safe, beginner-friendly behaviour-based detection demo.",
             size=13, color=SOFT, align=PP_ALIGN.CENTER)

    # Editable presenter card
    add_rect(slide, 2.6, 4.85, 8.13, 1.3, fill=PANEL, line=BORDER, radius=0.08)
    add_rect(slide, 2.76, 5.05, 0.055, 0.9, fill=AMBER, radius=0.5)
    add_rich(slide, 2.98, 4.98, 7.6, 0.3, [[
        ("PRESENTED BY", {"size": 10.5, "color": AMBER, "bold": True}),
        ("   (edit these fields)", {"size": 9, "color": MUTED}),
    ]])
    add_text(slide, 2.98, 5.3, 7.6, 0.7,
             "Group No.:  ________      Student Name:  ____________________________      Roll No.:  ________",
             size=12.5, color=TEXT, line_spacing=1.25)

    add_footer(slide, 12)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def build_presentation():
    for path in (DASHBOARD_IMG, NORMAL_IMG, ALERT_IMG):
        if not os.path.isfile(path):
            raise FileNotFoundError(
                "Screenshot not found: " + path + "\nRun screenshots/capture_screenshots.py first."
            )

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)

    slide_title(prs)          # 1
    slide_overview(prs)       # 2
    slide_problem(prs)        # 3
    slide_aim(prs)            # 4
    slide_existing(prs)       # 5
    slide_solution(prs)       # 6
    slide_technologies(prs)   # 7
    slide_design(prs)         # 8
    slide_results(prs)        # 9
    slide_evaluation(prs)     # 10
    slide_summary(prs)        # 11
    slide_thanks(prs)         # 12

    properties = prs.core_properties
    properties.title = "Ransomware Behavior Detection Simulator"
    properties.subject = "College mini-project: behaviour-based ransomware detection simulator"
    properties.author = "Group No. ____"
    properties.keywords = "ransomware, behaviour-based detection, Python, Tkinter, Watchdog, rolling window"
    properties.comments = "Group details on slides 1 and 12 are editable fields."

    prs.save(OUTPUT_FILE)
    print("Saved", OUTPUT_FILE, "with", len(prs.slides._sldIdLst), "slides")


if __name__ == "__main__":
    build_presentation()
