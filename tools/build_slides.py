"""Build the ChurnLens editable PowerPoint deck from outputs/results.json and outputs/figures/.

Usage (project environment with requirements-dev.txt installed):
    python tools/build_slides.py

Writes two files:
    submission/ChurnLens_Presentation.pptx          team copy (student details from private/team.json)
    reports/ChurnLens_Presentation_public.pptx      public copy (no student IDs)

All text is editable (text boxes, native tables); charts are the notebook's exported PNGs.
Every number is formatted from results.json. Speaker notes name the presenter of each slide.
"""
from __future__ import annotations

import json
from functools import partial
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt
from team import load_team, presenter_names, students

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "outputs" / "results.json").read_text(encoding="utf-8"))
FIG = ROOT / "outputs" / "figures"

FONT = "Calibri"
NAVY, INK, INK_2, MUTED = (RGBColor.from_string(c) for c in ("14213D", "191919", "4A4A4A", "6B6B6B"))
BLUE, ORANGE, WHITE = RGBColor.from_string("257DE0"), RGBColor.from_string("F47230"), RGBColor.from_string("FFFFFF")
TINT, TINT_O, RULE = RGBColor.from_string("EEF4FB"), RGBColor.from_string("FDF0E9"), RGBColor.from_string("D0D0D0")
ICE = RGBColor.from_string("C9D8EE")
W, H = 13.333, 7.5
MARGIN = 0.6


# ---------------------------------------------------------------- numbers
def pct(x: float, d: int = 1) -> str:
    return f"{x * 100:.{d}f}%"


def rate(rec: dict) -> float:
    return rec["churned"] / rec["customers"]


s1, s2, s3, s4, s5 = (R[k] for k in ("stage1", "stage2", "stage3", "stage4", "stage5"))
q1c, q1n = s3["q1"]["Complaint"], s3["q1"]["No complaint"]
d1c, d1n = s3["q1_one_copy_per_row"]["Complaint"], s3["q1_one_copy_per_row"]["No complaint"]
BANDS = s3["q2_no_complaint_call_bands"]
PAYG, CONTRACT = s3["q3_by_tariff"]["Pay as you go"], s3["q3_by_tariff"]["Contractual"]
TEN = s3["q3_by_tenure"]
SP, CM, M = s4["split"], s4["confusion_matrix"], s4["metrics"]
CAP, C10, EB, DC = s4["capacity"], s4["capacity"]["10%"], s4["equal_budget"], s5["decline_check"]
ERR = s4["errors_by_complaint"]
SMALL_CELL = s3["q3_tariff_x_tenure"]["Contractual | 0–12"]["customers"]
CHURN_ALL = q1c["churned"] + q1n["churned"]
QUIET_SHARE = q1n["churned"] / CHURN_ALL
LOW_CUST = BANDS["0"]["customers"] + BANDS["1–20"]["customers"]
LOW_CHURN = BANDS["0"]["churned"] + BANDS["1–20"]["churned"]


# ---------------------------------------------------------------- drawing helpers
def box(slide, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.RECTANGLE, name=None):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        shp.adjustments[0] = 0.06
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1)
    shp.shadow.inherit = False
    if name:
        shp.name = name
    return shp


def text(slide, x, y, w, h, paragraphs, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, name=None, space_after=4, line_spacing=1.05):
    """paragraphs: str or list of str / list of (text, {bold, color, size, italic}) runs."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    if isinstance(paragraphs, str):
        paragraphs = [paragraphs]
    for i, para in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        p.line_spacing = line_spacing
        runs = [(para, {})] if isinstance(para, str) else para
        for t, opt in runs:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = FONT
            f.size = Pt(opt.get("size", size))
            f.bold = opt.get("bold", bold)
            f.italic = opt.get("italic", False)
            f.color.rgb = opt.get("color", color)
    return tb


def title(slide, words, dark=False):
    ph = slide.shapes.title
    ph.left, ph.top, ph.width, ph.height = Inches(MARGIN), Inches(0.42), Inches(W - 2 * MARGIN), Inches(0.9)
    tf = ph.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_right = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    r = p.add_run()
    r.text = words
    r.font.name, r.font.size, r.font.bold = FONT, Pt(30), True
    r.font.color.rgb = WHITE if dark else NAVY


def picture(slide, name, x, y, w=None, h=None):
    iw, ih = Image.open(FIG / name).size
    if w is not None and h is not None:
        w = min(w, h * iw / ih)
    elif w is None:
        w = h * iw / ih
    pic = slide.shapes.add_picture(str(FIG / name), Inches(x), Inches(y), width=Inches(w))
    pic.name = name
    return pic


def footer(slide, number, dark=False, source=True):
    c = ICE if dark else MUTED
    label = "ChurnLens · CSE322 Big Data Analytics 1"
    if source:
        label += " · Data: UCI Iranian Churn (CC BY 4.0)"
    text(slide, MARGIN, H - 0.42, 9, 0.3, label, size=10, color=c, name="Footer")
    text(slide, W - MARGIN - 1, H - 0.42, 1, 0.3, str(number), size=10, color=c, align=PP_ALIGN.RIGHT,
         name="Slide number")


def stat(slide, x, y, w, h, value, label, fill=TINT, value_color=NAVY, value_size=30):
    box(slide, x, y, w, h, fill=fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=f"Stat card {value}")
    text(slide, x + 0.2, y + 0.12, w - 0.4, 0.62, value, size=value_size, bold=True, color=value_color)
    text(slide, x + 0.2, y + 0.12 + value_size / 72 * 1.25, w - 0.4, h - 0.3 - value_size / 72 * 1.25, label,
         size=14, color=INK_2, line_spacing=1.0)


def table(slide, rows, x, y, col_w, row_h=0.36, size=14, numeric=()):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(sum(col_w)),
                                   Inches(row_h * len(rows)))
    shape.name = "Table"
    tbl = shape.table
    tbl.first_row = True
    tbl.horz_banding = False
    for j, wdt in enumerate(col_w):
        tbl.columns[j].width = Inches(wdt)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if i == 0 else (WHITE if i % 2 else TINT)
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.RIGHT if (j in numeric and i > 0) else PP_ALIGN.LEFT
            r = p.add_run()
            r.text = str(val)
            r.font.name, r.font.size = FONT, Pt(size)
            r.font.bold = i == 0
            r.font.color.rgb = WHITE if i == 0 else INK
    return shape


def dark(slide):
    """Navy slide background (a background fill, so it never covers the title placeholder)."""
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = NAVY


def notes(slide, presenter, script, *, presenters, closing=None):
    """Write the script, with a handover only when the roles have separate presenters."""
    name = presenters.get(presenter)
    if closing is None:
        text_ = f"Presenter: {name}\n\n{script}" if name else script
    else:
        last = presenters.get("Student A")
        if name and last and name != last:
            text_ = f"Presenters: {name}, then {last}\n\n{name}: {script}\n\n{last}: {closing}"
        else:
            header = f"Presenter: {name}\n\n" if name else ""
            text_ = f"{header}{script}\n\n{closing}"
    slide.notes_slide.notes_text_frame.text = text_


# ---------------------------------------------------------------- slides
def team_lines(public: bool, team) -> tuple[list[str], bool]:
    if public:
        return ["Public copy: student names and IDs omitted"], True
    listed = students(team)
    if listed:
        lines = [f"{s['name']} · {s['id']}" for s in listed]
        if team.get("instructor"):
            lines.append(f"Instructor: {team['instructor']}")
        return lines, True
    return ["Student names and IDs: to be completed by the team"], False


def slide_title(prs, write_notes, public, team):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    dark(s)
    text(s, MARGIN + 0.1, 1.55, 11, 1.1, "ChurnLens", size=60, bold=True, color=WHITE, name="Project name")
    text(s, MARGIN + 0.1, 2.75, 11.5, 1.2, "Which customers would a complaints-only strategy miss?", size=30,
         color=ICE, name="Subtitle")
    text(s, MARGIN + 0.1, 4.15, 11, 0.5,
         "CSE322 Big Data Analytics 1 · Final project · Alamein International University · December 2026",
         size=16, color=ICE, name="Course line")
    lines, ok = team_lines(public, team)
    if ok:
        text(s, MARGIN + 0.1, 5.0, 11, 1.0, lines, size=16, color=WHITE, name="Team")
    else:
        box(s, MARGIN + 0.1, 5.0, 7.4, 0.55, fill=None, line=ORANGE, name="Team placeholder")
        text(s, MARGIN + 0.25, 5.07, 7.2, 0.45, lines[0], size=16, color=WHITE, anchor=MSO_ANCHOR.MIDDLE,
             name="Team")
    footer(s, 1, dark=True)
    write_notes(s, "Student A",
          "Good morning. Our project is ChurnLens. We used a public telecom dataset to ask a practical question: "
          "if a retention team only listens to complaints, which customers who are about to leave does it miss? "
          "The presentation covers the problem, data preparation, findings and model results, "
          "then closes with a proposed pilot.")


def slide_problem(prs, write_notes):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    title(s, "Complaints flag churn, but most churners have no recorded complaint")
    box(s, MARGIN, 1.55, 4.6, 4.95, fill=TINT_O, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name="Headline card")
    text(s, MARGIN + 0.3, 1.8, 4.0, 1.2, pct(QUIET_SHARE), size=66, bold=True, color=ORANGE, name="Headline")
    text(s, MARGIN + 0.3, 3.05, 4.0, 1.0, f"of all {CHURN_ALL} churners had no recorded complaint", size=20,
         color=INK, name="Headline label")
    text(s, MARGIN + 0.3, 4.3, 4.0, 2.0,
         [f"{s1['rows']:,} customers · {pct(s1['prevalence'])} churned",
          f"Complainers churn at {pct(rate(q1c))}, others at {pct(rate(q1n))}",
          "A retention team can review only a small share"], size=16, color=INK_2, space_after=8)
    qs = [("Q1", "How much more do complainers churn, and what share of churners had no recorded complaint?"),
          ("Q2", "Without a complaint, how does churn change with call activity?"),
          ("Q3", "How does churn differ by tariff plan and subscription length?"),
          ("Q4", "With capacity for 10% of customers, how many churners does a ranked list find vs random?")]
    for i, (q, t) in enumerate(qs):
        y = 1.55 + i * 1.27
        box(s, 5.65, y, 7.08, 1.1, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=f"{q} card")
        text(s, 5.9, y, 0.8, 1.1, q, size=24, bold=True, color=BLUE, anchor=MSO_ANCHOR.MIDDLE, name=f"{q} label")
        text(s, 6.75, y, 5.8, 1.1, t, size=16, color=INK, anchor=MSO_ANCHOR.MIDDLE, name=f"{q} text")
    footer(s, 2)
    write_notes(s, "Student A",
          f"The dataset has {s1['rows']:,} customers and {pct(s1['prevalence'])} of them churned. Complaints are a "
          f"strong signal: complainers churned at {pct(rate(q1c))} against {pct(rate(q1n))} for everyone else. "
          f"But complainers are a small group, so {pct(QUIET_SHARE)} of all churners had no recorded complaint. "
          "That is the "
          "business problem: a complaints-only strategy misses most of the people who leave. We turned this into "
          "four questions. Q1 to Q3 describe who churns. Q4 asks whether a simple model can help a team that can "
          "only review 10% of customers.")


def slide_method(prs, write_notes):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    title(s, "One reproducible pipeline from raw file to decision")
    steps = [("Source", f"UCI Iranian Churn, {s1['rows']:,} rows × {s1['columns']} columns; SHA-256 checked"),
             ("Audit & clean", "No missing values; row-wise fixes only; nothing dropped"),
             ("Explore", "Churn rates with 95% Wilson intervals for Q1, Q2 and Q3"),
             ("Split", f"Group-aware: {SP['train_rows']:,} train / {SP['test_rows']} test rows, no shared profile"),
             ("Model", "Pipeline: scaling + one-hot fitted on training rows, then LogisticRegression"),
             ("Evaluate", "Accuracy, confusion matrix, precision, recall, F1; 5/10/20% capacity simulation")]
    bw, gap, y = 1.88, 0.16, 1.75
    for i, (head, body) in enumerate(steps):
        x = MARGIN + i * (bw + gap)
        fill = NAVY if i in (3, 4) else TINT
        box(s, x, y, bw, 2.75, fill=fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=f"Step {i + 1}")
        text(s, x + 0.15, y + 0.15, bw - 0.3, 0.45, f"{i + 1}", size=22, bold=True,
             color=ORANGE if i in (3, 4) else BLUE)
        text(s, x + 0.15, y + 0.62, bw - 0.3, 0.45, head, size=17, bold=True,
             color=WHITE if i in (3, 4) else NAVY)
        text(s, x + 0.15, y + 1.08, bw - 0.3, 1.6, body, size=14, color=ICE if i in (3, 4) else INK_2,
             line_spacing=1.0)
    text(s, MARGIN, 4.85, W - 2 * MARGIN, 1.9,
         [[("Inputs (9, fixed before modelling): ", {"bold": True}),
           ("call failures, subscription length, seconds of use, calls, SMS, distinct numbers, complaint, "
            "tariff plan, charge level", {})],
          [("Excluded: ", {"bold": True}),
           ("Status (close to inactivity), Customer Value (unpublished formula), Age and Age Group", {})],
          [("Leakage control: ", {"bold": True}),
           (f"identical input profiles stay on one side ({SP['profile_groups']:,} groups, built without the "
            "label); preprocessing learns from training rows only; one evaluation, no tuning on the test set",
            {})]], size=16, space_after=8)
    footer(s, 3)
    write_notes(s, "Student B",
          "This is our workflow. We verify the raw file with a SHA-256 hash, audit it, and clean it with fixed "
          "row-wise rules. We explore the questions with churn rates and 95% Wilson confidence intervals. For the "
          f"model we use the nine inputs shown. We split by identical input profile so that no profile appears in "
          f"both training and test data: {SP['train_rows']:,} training rows and {SP['test_rows']} test rows. "
          "Scaling and one-hot encoding are inside a scikit-learn Pipeline, so they learn only from the training "
          "rows. We excluded Status because it is close to inactivity, and Customer Value because its formula is "
          "not published.")


def slide_cleaning(prs, write_notes):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    title(s, "Cleaning kept every row and made every decision visible")
    rows = [["Check", "Before (raw)", "After (clean)"],
            ["Rows", f"{s1['rows']:,}", f"{s1['rows']:,} (none removed)"],
            ["Missing / blank / non-numeric", f"{s2['null_cells']} / {s2['blank_cells']} / "
             f"{s2['unparseable_cells']}", "Nothing to impute"],
            ["Exact repeated rows", f"{s2['exact_repeats_beyond_first']} beyond first copy",
             "Kept; group-aware split"],
            ["Charge Amount code 10", f"{s2['charge_code_10_rows']} rows", "Category “unknown”, flagged"],
            ["Zero calls", f"{s2['zero_call_rows']} rows", "Kept, flagged"],
            ["Distinct numbers > calls", f"{s2['distinct_gt_calls_rows']} rows", "Kept, flagged"],
            ["Call failures > calls", f"{s2['failures_gt_calls_rows']} rows", "Kept, flagged"]]
    table(s, rows, MARGIN, 1.6, [3.6, 2.6, 2.9], row_h=0.52, size=15)
    x = 10.05
    box(s, x, 1.6, W - MARGIN - x, 4.16, fill=TINT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name="Sensitivity card")
    text(s, x + 0.22, 1.78, W - MARGIN - x - 0.44, 4.0,
         [[("Sensitivity check", {"bold": True, "color": NAVY, "size": 18})],
          f"With one copy per repeated row, complainers still churn at {pct(rate(d1c))} vs {pct(rate(d1n))}.",
          f"With all rows: {pct(rate(q1c))} vs {pct(rate(q1n))}.",
          [("Same conclusion.", {"bold": True})]], size=16, space_after=10)
    footer(s, 4)
    write_notes(s, "Student B",
          f"The file had no missing or non-numeric cells. We did not delete anything. There are "
          f"{s2['exact_repeats_beyond_first']} exact repeated rows, but without customer IDs we cannot prove they "
          f"are errors, so we kept them and handled them in the split. {s2['charge_code_10_rows']} rows had a "
          "charge code 10 that the documentation does not define, so we mapped it to an 'unknown' category. "
          "Unusual combinations were kept and flagged for review. To be safe, we repeated the main comparison with "
          f"one copy per repeated row: complainers churn at {pct(rate(d1c))} against {pct(rate(d1n))}, the same "
          "conclusion.")


def slide_findings_12(prs, write_notes):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    title(s, "Q1–Q2: most churners have no recorded complaint; many barely call")
    picture(s, "chart2_share_of_churn_by_complaint.png", MARGIN, 1.55, w=6.0, h=3.4)
    picture(s, "chart3_no_complaint_churn_by_calls.png", 6.95, 1.45, w=5.8, h=3.55)
    text(s, MARGIN, 4.95, 5.9, 1.5,
         [[("Q1  ", {"bold": True, "color": BLUE}),
           (f"Complainers churn {pct(rate(q1c))} vs {pct(rate(q1n))}, yet {pct(QUIET_SHARE)} of churners "
            "had no recorded complaint", {})]], size=16)
    text(s, 6.95, 4.95, 5.8, 1.5,
         [[("Q2  ", {"bold": True, "color": BLUE}),
           (f"Without a complaint: {pct(rate(BANDS['0']))} churn at 0 calls, {pct(rate(BANDS['101+']))} at 101+. "
            f"The two lowest bands hold {pct(LOW_CHURN / q1n['churned'])} of these churners", {})]], size=16)
    footer(s, 5)
    write_notes(s, "Student A",
          f"On the left: of the {CHURN_ALL} churners, {q1n['churned']} had no recorded complaint. "
          "The lower bar repeats this "
          "with one copy per repeated row, and the picture is the same. On the right we look only at customers "
          f"without a complaint. Churn falls steadily with call activity, from {pct(rate(BANDS['0']))} at zero "
          f"calls to {pct(rate(BANDS['101+']))} at more than 100 calls. The error bars are 95% Wilson intervals. "
          f"The two lowest bands are only {pct(LOW_CUST / q1n['customers'])} of these customers but "
          f"{pct(LOW_CHURN / q1n['churned'])} of their churners. So low usage is a warning sign that complaints "
          "cannot show.")


def slide_findings_3(prs, write_notes):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    title(s, "Q3: pay-as-you-go customers in their first year churn most")
    picture(s, "chart4_churn_by_tariff_and_tenure.png", MARGIN, 1.55, w=8.2, h=4.1)
    x = 9.15
    stat(s, x, 1.55, W - MARGIN - x, 1.45, pct(rate(PAYG)), "pay-as-you-go churn", fill=TINT)
    stat(s, x, 3.15, W - MARGIN - x, 1.45, pct(rate(CONTRACT)), "contractual churn", fill=TINT)
    stat(s, x, 4.75, W - MARGIN - x, 1.45, pct(rate(TEN["0–12"])), "first-year churn (0–12 months)",
         fill=TINT_O, value_color=ORANGE)
    text(s, MARGIN, 5.85, 8.2, 0.9,
         "Not a simple decline with tenure: 13–24 months is lowest. The contractual first-year cell has only "
         f"{SMALL_CELL} customers, so it is illustrative only.", size=14, color=INK_2)
    footer(s, 6)
    write_notes(s, "Student A",
          f"Pay-as-you-go customers churned at {pct(rate(PAYG))} and contractual customers at "
          f"{pct(rate(CONTRACT))}. The first year is the riskiest period at {pct(rate(TEN['0–12']))}, but churn "
          f"does not simply fall with tenure: 13 to 24 months is lowest at {pct(rate(TEN['13–24']))}, and 25 to 36 "
          f"months rises again to {pct(rate(TEN['25–36']))}. The hatched cell has only {SMALL_CELL} customers, "
          "so we do not draw conclusions from it. These are associations, not causes. "
          "Next, the model evaluation shows how well these signals work together.")


def slide_performance(prs, write_notes):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    title(s, "The model is precise, but at 0.50 it misses most quiet churners")
    picture(s, "model_confusion_matrix.png", MARGIN, 1.5, w=5.9, h=4.55)
    x0, cw, ch, g = 6.85, 2.85, 1.35, 0.18
    cards = [(pct(M["accuracy"]), f"accuracy vs {pct(s4['baseline_accuracy'])} always “stays”"),
             (pct(M["precision"]), f"precision: {CM['tp']} of {CM['tp'] + CM['fp']} flags churned"),
             (pct(M["recall"]), f"recall: {CM['tp']} of {SP['test_churners']} churners found"),
             (pct(M["average_precision"]), f"average precision vs {pct(s4['test_prevalence'])} random")]
    for i, (v, lab) in enumerate(cards):
        stat(s, x0 + (i % 2) * (cw + g), 1.5 + (i // 2) * (ch + g), cw, ch, v, lab,
             fill=TINT_O if i == 2 else TINT, value_color=ORANGE if i == 2 else NAVY, value_size=28)
    box(s, x0, 4.55, 2 * cw + g, 1.5, fill=NAVY, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name="Recall message")
    text(s, x0 + 0.22, 4.62, 2 * cw + g - 0.44, 1.38,
         [[(f"{ERR['FN']['No complaint']} of {CM['fn']}", {"bold": True, "color": ORANGE}),
           (" missed churners had no recorded complaint. At this threshold the model acts mostly like a complaint "
            "detector.", {"color": WHITE})]], size=16, anchor=MSO_ANCHOR.MIDDLE)
    footer(s, 7)
    write_notes(s, "Student B",
          f"On {SP['test_rows']} unseen test customers the model is {pct(M['accuracy'])} accurate, against "
          f"{pct(s4['baseline_accuracy'])} for always predicting 'stays'. Precision is high: only {CM['fp']} of "
          f"{CM['tp'] + CM['fp']} flagged customers stayed. But recall is low: it found {CM['tp']} of "
          f"{SP['test_churners']} churners. {ERR['FN']['No complaint']} of the {CM['fn']} missed churners had "
          "no recorded complaint in months 1–9. At the 0.50 threshold, many quiet churners from "
          "Q1 stay hidden. We did not move the threshold to improve recall, because choosing it on the test data "
          "would bias the result. The intervals are wide because there are only "
          f"{SP['test_churners']} test churners: recall is between {pct(M['recall_ci95'][0])} and "
          f"{pct(M['recall_ci95'][1])}.")


def slide_capacity(prs, write_notes):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    title(s, f"Q4: the top 10% holds {C10['churners_found']} of {SP['test_churners']} churners, "
             f"{C10['lift']:.2f}× a random list")
    picture(s, "model_capacity.png", MARGIN, 1.5, w=7.0, h=4.6)
    x, w = 8.05, W - MARGIN - 8.05
    stat(s, x, 1.5, w, 1.35, f"{C10['churners_found']} vs {C10['random_expected_hits']:.1f}",
         f"churners in top {C10['k_reviewed']} vs random expectation")
    stat(s, x, 3.0, w, 1.35, f"{C10['found_without_complaint']} of {C10['non_complainers_reviewed']}",
         f"non-complainers on the list churned ({pct(DC['non_complainer_rate_on_list'])} vs "
         f"{pct(DC['non_complainer_base_rate'])} base)", fill=TINT_O, value_color=ORANGE)
    stat(s, x, 4.5, w, 1.35, f"{EB['model_hits']} vs {EB['complaints_only_hits']}",
         f"equal budget of {EB['k']}: model vs complaints-only list")
    text(s, MARGIN, 6.2, W - 2 * MARGIN, 0.6,
         "Retrospective simulation on held-out rows. It does not show that contacting anyone changes their decision.",
         size=14, color=INK_2)
    footer(s, 8)
    write_notes(s, "Student B",
          "Here we rank the same test customers by predicted risk and imagine reviewing the top 5%, 10% or 20%. At "
          f"10%, that is {C10['k_reviewed']} customers, the list holds {C10['churners_found']} of "
          f"{SP['test_churners']} churners, against about {C10['random_expected_hits']:.0f} for a random list. "
          f"Precision is {pct(C10['precision_at_k'])}. Be careful: most of them complained, and at an equal budget "
          f"of {EB['k']} reviews the model finds {EB['model_hits']} churners against {EB['complaints_only_hits']} "
          f"for complaints only, so the gain there is small. The real added value is the "
          f"{C10['non_complainers_reviewed']} non-complainers on the list: {C10['found_without_complaint']} of them "
          f"churned, {pct(DC['non_complainer_rate_on_list'])}, against {pct(DC['non_complainer_base_rate'])} for "
          "non-complainers in general. This is a simulation, not proof that contact keeps customers.")


def slide_close(prs, write_notes):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    dark(s)
    title(s, "Recommendation: a small randomized pilot, not a roll-out", dark=True)
    cols = [("Keep", "Handle complaints first: still the strongest single signal (Q1)."),
            ("Add", "Review the model's top 10%, focusing on the non-complainers it adds, plus low-usage and "
                    "first-year pay-as-you-go customers (Q2–Q3)."),
            ("Test", "Randomly split flagged non-complainers into contacted / not contacted; compare who is still "
                     "active after 3 months; measure precision in the not-contacted group."),
            ("Stop if", f"Non-complainers on the list do not churn clearly above the "
                        f"{pct(DC['non_complainer_base_rate'])} base rate, or the customer mix shifts.")]
    cw, g = 2.88, 0.18
    for i, (h, b) in enumerate(cols):
        x = MARGIN + i * (cw + g)
        box(s, x, 1.55, cw, 2.85, fill=RGBColor.from_string("1F3157"), shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            name=f"{h} card")
        text(s, x + 0.2, 1.7, cw - 0.4, 0.5, h, size=20, bold=True, color=ORANGE)
        text(s, x + 0.2, 2.25, cw - 0.4, 2.1, b, size=15, color=WHITE, line_spacing=1.0)
    text(s, MARGIN, 4.7, W - 2 * MARGIN, 0.45, "Limits", size=18, bold=True, color=ORANGE)
    text(s, MARGIN, 5.15, W - 2 * MARGIN, 0.95,
         f"One provider, data published in 2020, one split, only {SP['test_churners']} test churners (wide intervals). "
         "Associations, not causes: only the pilot can show that contact changes behaviour.", size=15, color=ICE)
    text(s, MARGIN, 6.05, W - 2 * MARGIN, 0.7,
         f"Conclusion: complaints are strong but incomplete ({pct(QUIET_SHARE)} of churners had no recorded "
         "complaint). "
         "A leakage-safe Logistic Regression ranks churners well, but should guide a pilot, not decide alone.",
         size=16, bold=True, color=WHITE)
    footer(s, 9, dark=True, source=False)
    write_notes(s, "Student B",
          "The recommendation has four parts. Keep handling complaints first. Add the model's top 10% "
          "as a small pilot, focusing on the non-complainers it adds. Run it as a randomized test, because only a "
          "test can show whether contact changes behaviour. And stop if the list stops finding non-complainers "
          "who churn more than average.",
          closing="The study limits are clear: one provider, data published in 2020, one "
          f"split and only {SP['test_churners']} test churners. To conclude: complaints are a strong but "
          f"incomplete signal, since {pct(QUIET_SHARE)} of churners had no recorded complaint. A simple, leakage-safe "
          "model can rank customers usefully, but it should guide a pilot, not make decisions on its own. Thank "
          "you. I welcome questions.")


def build(path: Path, public: bool) -> None:
    team = None if public else load_team()
    write_notes = partial(notes, presenters={} if public else presenter_names(team))
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(int(Inches(W))), Emu(int(Inches(H)))
    prs.core_properties.title = "ChurnLens: which customers would a complaints-only strategy miss?"
    prs.core_properties.author = "ChurnLens team" if public else "CSE322 project team"
    prs.core_properties.last_modified_by = prs.core_properties.author
    slide_title(prs, write_notes, public, team)
    slide_problem(prs, write_notes)
    slide_method(prs, write_notes)
    slide_cleaning(prs, write_notes)
    slide_findings_12(prs, write_notes)
    slide_findings_3(prs, write_notes)
    slide_performance(prs, write_notes)
    slide_capacity(prs, write_notes)
    slide_close(prs, write_notes)
    path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(path)
    print(f"Wrote {path.name} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    build(ROOT / "submission" / "ChurnLens_Presentation.pptx", public=False)
    build(ROOT / "reports" / "ChurnLens_Presentation_public.pptx", public=True)
