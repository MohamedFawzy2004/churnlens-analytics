"""Build the ChurnLens PDF report from outputs/results.json and outputs/figures/.

Usage (project environment with requirements-dev.txt installed):
    python tools/build_report.py

Writes two files:
    submission/ChurnLens_Report.pdf         team copy (student details from private/team.json)
    reports/ChurnLens_Report_public.pdf     public copy (no student IDs)

Every number in the text is formatted from results.json, never typed by hand.
If private/team.json is missing, the team copy shows a visible placeholder.
"""
from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    CondPageBreak,
    Image,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from team import COMPLETE, load_team, students, team_status

ROOT = Path(__file__).resolve().parents[1]
RESULTS = json.loads((ROOT / "outputs" / "results.json").read_text(encoding="utf-8"))
FIG = ROOT / "outputs" / "figures"

INK, INK_2, RULE = colors.HexColor("#191919"), colors.HexColor("#555555"), colors.HexColor("#c9c9c9")
BLUE, ORANGE, TINT = colors.HexColor("#257de0"), colors.HexColor("#f47230"), colors.HexColor("#f3f6fa")


# ---------------------------------------------------------------- formatting helpers
def pct(x: float, d: int = 1) -> str:
    return f"{x * 100:.{d}f}%"


def ci(low: float, high: float) -> str:
    return f"95% CI {pct(low)}–{pct(high)}"


def signed(x: float) -> str:
    return f"{x:+.2f}".replace("-", "−")


def n(x: int) -> str:
    return f"{x:,}"


def rate(rec: dict) -> float:
    return rec["churned"] / rec["customers"]


def rate_ci(rec: dict) -> str:
    return ci(rec["ci95_low"], rec["ci95_high"])


# ---------------------------------------------------------------- fonts and styles
def register_fonts() -> tuple[str, str, str]:
    font_dir = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    files = {"Body": "segoeui.ttf", "Body-Bold": "segoeuib.ttf", "Body-Italic": "segoeuii.ttf"}
    if all((font_dir / f).exists() for f in files.values()):
        for name, f in files.items():
            pdfmetrics.registerFont(TTFont(name, str(font_dir / f)))
        pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold", italic="Body-Italic",
                                      boldItalic="Body-Bold")
        return "Body", "Body-Bold", "Body-Italic"
    print("Segoe UI not found; using Helvetica (layout may differ slightly).", file=sys.stderr)
    return "Helvetica", "Helvetica-Bold", "Helvetica-Oblique"


REG, BOLD, ITAL = register_fonts()
S = {
    "title": ParagraphStyle("title", fontName=BOLD, fontSize=19, leading=23, textColor=INK, spaceAfter=4),
    "subtitle": ParagraphStyle("subtitle", fontName=REG, fontSize=10.5, leading=14, textColor=INK_2),
    "h1": ParagraphStyle("h1", fontName=BOLD, fontSize=12.5, leading=16, textColor=INK, spaceBefore=10,
                         spaceAfter=4),
    "body": ParagraphStyle("body", fontName=REG, fontSize=9.4, leading=13.2, textColor=INK, spaceAfter=5,
                           alignment=TA_LEFT),
    "bullet": ParagraphStyle("bullet", fontName=REG, bulletFontName=REG, fontSize=9.4, leading=13.2, textColor=INK,
                             leftIndent=11,
                             bulletIndent=2, spaceAfter=2.5),
    "caption": ParagraphStyle("caption", fontName=ITAL, fontSize=8.2, leading=11, textColor=INK_2,
                              spaceBefore=2, spaceAfter=8),
    "cell": ParagraphStyle("cell", fontName=REG, fontSize=8.4, leading=10.8, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName=BOLD, fontSize=8.4, leading=10.8, textColor=INK),
    "kpi": ParagraphStyle("kpi", fontName=BOLD, fontSize=15, leading=18, textColor=INK),
    "kpil": ParagraphStyle("kpil", fontName=REG, fontSize=7.8, leading=10, textColor=INK_2),
    "ref": ParagraphStyle("ref", fontName=REG, fontSize=8.4, leading=11.4, textColor=INK, leftIndent=12,
                          firstLineIndent=-12, spaceAfter=3),
}


def P(text: str, style: str = "body") -> Paragraph:
    return Paragraph(text, S[style])


def bullets(items: list[str]) -> list[Paragraph]:
    return [Paragraph(t, S["bullet"], bulletText="•") for t in items]


def table(rows: list[list[str]], widths: list[float], numeric_cols: tuple[int, ...] = ()) -> Table:
    body = [[Paragraph(str(c), S["cellb" if r == 0 else "cell"]) for c in row] for r, row in enumerate(rows)]
    t = Table(body, colWidths=[w * cm for w in widths], hAlign="LEFT", repeatRows=1)
    style = [("LINEABOVE", (0, 0), (-1, 0), 0.8, INK), ("LINEBELOW", (0, 0), (-1, 0), 0.5, INK),
             ("LINEBELOW", (0, -1), (-1, -1), 0.8, INK), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
             ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    for r in range(1, len(rows) - 1):
        style.append(("LINEBELOW", (0, r), (-1, r), 0.25, RULE))
    for c in numeric_cols:
        for r in range(len(rows)):
            body[r][c].style = ParagraphStyle("num", parent=body[r][c].style, alignment=2)
    t.setStyle(TableStyle(style))
    return t


def figure(name: str, width_cm: float, caption: str) -> KeepTogether:
    from PIL import Image as PILImage
    path = FIG / name
    w, h = PILImage.open(path).size
    img = Image(str(path), width=width_cm * cm, height=width_cm * cm * h / w)
    img.hAlign = "LEFT"
    return KeepTogether([img, P(caption, "caption")])


# ---------------------------------------------------------------- content
def team_block(public: bool) -> list:
    if public:
        return [P("Public copy: student names and IDs are omitted.", "subtitle")]
    team = load_team()
    listed = students(team)
    if listed:
        lines = [f"{escape(s['name'])} ({escape(s['id'])})" for s in listed]
        extra = [f"Instructor: {escape(team['instructor'])}"] if team.get("instructor") else []
        if team_status(team)[0] != COMPLETE:
            extra.append("Submission draft pending team confirmation.")
        return [P(" · ".join(lines), "subtitle")] + [P(x, "subtitle") for x in extra]
    box = Table([[P("<b>To be completed by the team before submission:</b> student names and IDs "
                    "(add them to private/team.json and rebuild).", "cell")]], colWidths=[17 * cm])
    box.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1, ORANGE), ("BACKGROUND", (0, 0), (-1, -1),
                                                                        colors.HexColor("#fff4ee")),
                             ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    return [box]


def kpi_row(items: list[tuple[str, str]]) -> Table:
    cells = [[P(v, "kpi"), P(label, "kpil")] for v, label in items]
    row = [Table([[a], [b]], colWidths=[3.25 * cm]) for a, b in cells]
    t = Table([row], colWidths=[3.4 * cm] * len(row), hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), TINT), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LINEBEFORE", (1, 0), (-1, 0), 0.6, colors.white),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def build_story(public: bool) -> list:
    s1, s2, s3, s4, s5 = (RESULTS[k] for k in ("stage1", "stage2", "stage3", "stage4", "stage5"))
    q1c, q1n = s3["q1"]["Complaint"], s3["q1"]["No complaint"]
    d1c, d1n = s3["q1_one_copy_per_row"]["Complaint"], s3["q1_one_copy_per_row"]["No complaint"]
    bands = s3["q2_no_complaint_call_bands"]
    payg, contract = s3["q3_by_tariff"]["Pay as you go"], s3["q3_by_tariff"]["Contractual"]
    tenure = s3["q3_by_tenure"]
    small = min(s3["q3_tariff_x_tenure"].items(), key=lambda kv: kv[1]["customers"])
    sp, cm_, m = s4["split"], s4["confusion_matrix"], s4["metrics"]
    cap, c10, eb, dc = s4["capacity"], s4["capacity"]["10%"], s4["equal_budget"], s5["decline_check"]
    err = s4["errors_by_complaint"]
    coef = s4["coefficients"]
    churn_all = q1c["churned"] + q1n["churned"]
    low_cust = bands["0"]["customers"] + bands["1–20"]["customers"]
    low_churn = bands["0"]["churned"] + bands["1–20"]["churned"]
    with (ROOT / "data" / "raw" / "Customer Churn.csv").open(newline="", encoding="utf-8-sig") as f:
        header = next(csv.reader(f))
    double_space = sum("  " in h for h in header)
    n_pred = s4["confusion_matrix"]["tp"] + s4["confusion_matrix"]["fp"]
    fn_nc, tp_nc = err["FN"]["No complaint"], err["TP"]["No complaint"]
    contract_share = contract["customers"] / s1["rows"]

    st: list = []
    st += [P("ChurnLens: which customers would a complaints-only strategy miss?", "title"),
           P("CSE322 Big Data Analytics 1 · Final project report · Alamein International University · "
             "December 2026", "subtitle"), Spacer(1, 5)]
    st += team_block(public)
    st += [Spacer(1, 8), P("Executive summary", "h1"),
           P(f"A telecom retention team can only review a limited number of customers. Using the public UCI "
             f"Iranian Churn dataset ({n(s1['rows'])} customers, {pct(s1['prevalence'])} churn), we asked how "
             f"much churn a complaints-only rule would miss and whether one Logistic Regression could rank "
             f"customers for review. Complainers churn far more often ({pct(rate(q1c))} vs {pct(rate(q1n))}), "
             f"yet <b>{pct(q1n['churned'] / churn_all)} of all churners had no recorded complaint</b>. On unseen test "
             f"customers the model reached {pct(m['accuracy'])} accuracy against {pct(s4['baseline_accuracy'])} "
             f"for always predicting “stays”, but at the 0.50 threshold it found only {pct(m['recall'])} of "
             f"churners. As a ranking it is more useful: reviewing the top 10% of test customers found "
             f"{c10['churners_found']} of {sp['test_churners']} churners, {c10['lift']:.2f} times a random list. "
             f"We recommend a small randomized pilot, not a roll-out."),
           kpi_row([(pct(q1n["churned"] / churn_all), "of churners had no recorded complaint"),
                    (pct(m["accuracy"]), f"test accuracy (reference {pct(s4['baseline_accuracy'])})"),
                    (pct(m["recall"]), "recall at threshold 0.50"),
                    (f"{c10['churners_found']} / {sp['test_churners']}", "churners in top 10% of test list"),
                    (f"{c10['lift']:.2f}×", "lift over random review at 10%")]),
           Spacer(1, 6)]

    st += [P("1. Problem, objective and questions", "h1"),
           P("Each row is one customer. Inputs summarise months 1–9 and the target <i>Churn</i> (1 = churned) is "
             "recorded at the end of month 12. The business objective is to decide where a limited review "
             "budget should go, and whether complaints alone are a good enough signal. We answer four "
             "questions:")]
    st += bullets([
        "<b>Q1.</b> How much more often do complainers churn, and what share of all churners had no recorded "
        "complaint?",
        "<b>Q2.</b> Among customers without a complaint, how does churn change with call activity?",
        "<b>Q3.</b> How does churn differ by tariff plan and subscription length?",
        "<b>Q4.</b> If the team can review only 10% of customers, how many churners does a model-ranked "
        "list find compared with a random list?"])

    st += [P("2. Dataset", "h1"),
           P(f"Iranian Churn, UCI Machine Learning Repository (2020), DOI 10.24432/C5JW3Z, licence CC BY 4.0. "
             f"The file has {n(s1['rows'])} rows and {s1['columns']} numeric columns: {s1['churn_cases']} churners "
             f"and {n(s1['non_churn_cases'])} non-churners, so a model that always predicts “stays” is already "
             f"{pct(1 - s1['prevalence'])} accurate on all rows. The raw CSV is kept unmodified and verified by "
             f"SHA-256 before every run. There are no customer IDs or dates.")]

    st += [P("3. Data cleaning and preprocessing", "h1"),
           P("The audit found no missing, blank or non-numeric cells, and no negative values. Cleaning is "
             "row-wise and fixed in advance, so no row is dropped and nothing is learned from the data at "
             "this stage. The table compares the file before and after cleaning.")]
    st.append(table([
        ["Check", "Before (raw)", "After (clean)", "Reason"],
        ["Rows", n(s1["rows"]), n(s1["rows"]), "No row removed"],
        ["Column names", f"{double_space} of {s1['columns']} with double spaces",
         "lower_case_with_underscores", "Reliable names"],
        ["Missing / blank / non-numeric", f"{s2['null_cells']} / {s2['blank_cells']} / "
         f"{s2['unparseable_cells']}", "Unchanged", "Nothing to impute"],
        ["Exact repeated rows", f"{s2['exact_repeats_beyond_first']} beyond first copy",
         "Kept; group-aware split", "No ID to prove they are errors"],
        ["Charge Amount code 10", f"{s2['charge_code_10_rows']} rows", "Category “unknown”; flag",
         "Code not documented"],
        ["Zero calls / distinct numbers &gt; calls / failures &gt; calls",
         f"{s2['zero_call_rows']} / {s2['distinct_gt_calls_rows']} / {s2['failures_gt_calls_rows']} rows",
         "Kept; each flagged", "Plausible or definitions unclear"],
    ], [3.9, 3.8, 4.1, 5.2]))
    st += [Spacer(1, 4),
           P(f"Because {s2['exact_repeats_beyond_first']} rows repeat another row exactly, we repeated the key "
             f"comparison with one copy per row: complainers {pct(rate(d1c))} vs non-complainers "
             f"{pct(rate(d1n))}, the same conclusion as with all rows ({pct(rate(q1c))} vs {pct(rate(q1n))}). "
             f"Model preprocessing (scaling and one-hot encoding) is not done here: it is fitted later, inside "
             f"the model pipeline, on training rows only.")]

    st += [CondPageBreak(5 * cm), P("4. Statistical analysis and findings", "h1"),
           P(f"Rates are shown with 95% Wilson confidence intervals, which stay inside 0–100% and behave well "
             f"for small groups. <b>Q1.</b> Complainers churned at {pct(rate(q1c))} ({q1c['churned']}/"
             f"{q1c['customers']}, {rate_ci(q1c)}) against {pct(rate(q1n))} for non-complainers "
             f"({rate_ci(q1n)}). Complainers are only {pct(q1c['customers'] / s1['rows'])} of customers, so most "
             f"churn comes from the larger, quieter group (Figure 1).")]
    st.append(figure("chart2_share_of_churn_by_complaint.png", 14.5,
                     f"Figure 1 (notebook Chart 2). Share of all {churn_all} churners by complaint status; "
                     f"the lower bar repeats the "
                     f"check with one copy per exact row."))
    st.append(P(f"<b>Q2.</b> Without a complaint, churn falls steadily with call activity: {pct(rate(bands['0']))} "
                f"at 0 calls ({rate_ci(bands['0'])}) down to {pct(rate(bands['101+']))} at 101+ calls "
                f"({rate_ci(bands['101+'])}). The two lowest bands hold {pct(low_cust / q1n['customers'])} of "
                f"non-complainers but {pct(low_churn / q1n['churned'])} of their churners "
                f"({low_churn}/{q1n['churned']}). Low usage is a clear warning sign that a complaints-only "
                f"rule cannot see (Figure 2)."))
    st.append(figure("chart3_no_complaint_churn_by_calls.png", 11.5,
                     "Figure 2 (notebook Chart 3). Churn rate of customers without a complaint, by number of "
                     "calls in months 1–9, "
                     "with 95% Wilson intervals."))
    st.append(P(f"<b>Q3.</b> Pay-as-you-go customers churned at {pct(rate(payg))} ({rate_ci(payg)}) against "
                f"{pct(rate(contract))} for contractual customers ({rate_ci(contract)}). By subscription length, "
                f"the first year is highest at {pct(rate(tenure['0–12']))} ({tenure['0–12']['churned']}/"
                f"{tenure['0–12']['customers']}), then 13–24 months {pct(rate(tenure['13–24']))}, 25–36 months "
                f"{pct(rate(tenure['25–36']))} and 37+ months {pct(rate(tenure['37+']))}. The pattern is not "
                f"a simple decline. One cell is very small ({escape(small[0])}, n = {small[1]['customers']}), so "
                f"it is illustrative only (Figure 3)."))
    st.append(figure("chart4_churn_by_tariff_and_tenure.png", 14.0,
                     "Figure 3 (notebook Chart 4). Churn rate by tariff plan and subscription length; "
                     "hatched cells have fewer than "
                     "30 customers."))

    st += [CondPageBreak(4 * cm), P("5. Predictive model", "h1"),
           P("We used one scikit-learn <b>LogisticRegression</b>, the permitted algorithm, with nine inputs "
             "fixed before modelling: call failures, subscription length, seconds of use, calls, SMS, distinct "
             "numbers called, complaint, tariff plan and charge level. <i>Status</i> was excluded as a "
             "conservative choice because it is close to inactivity; <i>Customer Value</i> has an unpublished "
             "formula; <i>Age</i> and <i>Age Group</i> add a personal attribute without a clear business use.")]
    st += bullets([
        f"<b>Group-aware split.</b> Rows with identical inputs form one group ({n(sp['profile_groups'])} groups, "
        f"built without the label), so no profile appears on both sides. StratifiedGroupKFold (5 folds, seed 42), "
        f"first fold only: {n(sp['train_rows'])} training rows ({sp['train_churners']} churners) and "
        f"{sp['test_rows']} test rows ({sp['test_churners']} churners), with no group or row overlap.",
        "<b>Leakage controls.</b> A Pipeline scales the six numeric inputs, passes the complaint flag through and "
        "one-hot encodes tariff and charge level. It is fitted on training rows only; an assertion confirms the "
        "scaler means equal the training means.",
        "<b>Frozen settings.</b> Default regularisation (L2), threshold 0.50, no tuning on the test set, one "
        "evaluation per run.",
        f"<b>Coefficients</b> (log-odds): complaint vs none {signed(coef['complains'])} (odds × "
        f"{2.718281828459045 ** coef['complains']:.1f}), calls {signed(coef['frequency_of_use'])} and SMS "
        f"{signed(coef['frequency_of_sms'])} per standard deviation, call failures {signed(coef['call_failure'])}. "
        f"These are associations with other inputs held fixed, not causes."])

    st += [CondPageBreak(5 * cm), P("6. Model evaluation", "h1")]
    st.append(table([
        ["Measure (test set, n = " + str(sp["test_rows"]) + ")", "Value", "Counts", "95% CI"],
        ["Majority-class reference accuracy", pct(s4["baseline_accuracy"]),
         f"{cm_['tn'] + cm_['fp']} / {sp['test_rows']}", "–"],
        ["Accuracy", pct(m["accuracy"]), f"{cm_['tn'] + cm_['tp']} / {sp['test_rows']}",
         f"{pct(m['accuracy_ci95'][0])}–{pct(m['accuracy_ci95'][1])}"],
        ["Precision (churn)", pct(m["precision"]), f"{cm_['tp']} / {n_pred}",
         f"{pct(m['precision_ci95'][0])}–{pct(m['precision_ci95'][1])}"],
        ["Recall (churn)", pct(m["recall"]), f"{cm_['tp']} / {sp['test_churners']}",
         f"{pct(m['recall_ci95'][0])}–{pct(m['recall_ci95'][1])}"],
        ["F1 (churn)", pct(m["f1"]), "–", "–"],
        ["Average precision (ranking)", pct(m["average_precision"]), f"random ≈ {pct(s4['test_prevalence'])}",
         "–"],
    ], [6.2, 2.4, 4.0, 4.4], numeric_cols=(1,)))
    st += [Spacer(1, 6),
           P(f"<b>Reading the matrix (Figure 4).</b> {cm_['tp']} churners were correctly flagged (TP) and {cm_['tn']} "
             f"stayers correctly cleared (TN). Only {cm_['fp']} flagged customers stayed (FP), so a contact list "
             f"built from the flags is rarely wasted. The cost is the {cm_['fn']} churners the model missed (FN): "
             f"they would receive no retention offer."),
           P(f"<b>Why recall is low, and what it means.</b> At the 0.50 threshold the model behaves mostly like a "
             f"complaint detector: {err['TP']['Complaint']} of the {cm_['tp']} correct flags are complainers, "
             f"and {fn_nc} of the {cm_['fn']} missed churners had no recorded complaint. Only {tp_nc} of "
             f"{tp_nc + fn_nc} churners without a complaint were flagged. For the business this means the quiet "
             f"churners, the group Q1 shows matters most, are still largely missed. We did not lower the "
             f"threshold to raise recall, because choosing it on the test set would bias the reported results. "
             f"Ranking by score with a fixed review budget (Section 7) is the honest way to trade precision for "
             f"recall: at 20% capacity recall rises to {pct(cap['20%']['recall_at_k'])} while precision falls to "
             f"{pct(cap['20%']['precision_at_k'])}."),
           figure("model_confusion_matrix.png", 11.0,
                  "Figure 4. Confusion matrix on the unseen test rows (rows = actual, columns = predicted, "
                  "labels [0, 1]).")]

    st += [CondPageBreak(5 * cm), P("7. Retention capacity simulation (Q4)", "h1"),
           P("We ranked the same test customers by predicted churn score and simulated reviewing the top 5%, "
             "10% and 20% (k rounded up; ties broken by a seeded order that ignores the labels). This is a "
             "retrospective simulation on held-out rows. It does not show that contacting anyone changes "
             "their decision.")]
    rows = [["Capacity", "Reviewed (k)", "Churners found", "No complaint", "Precision@k", "Recall@k",
             "Random expected", "Lift"]]
    for p in ("5%", "10%", "20%"):
        r = cap[p]
        rows.append([p, str(r["k_reviewed"]), str(r["churners_found"]), str(r["found_without_complaint"]),
                     pct(r["precision_at_k"]), pct(r["recall_at_k"]), f"{r['random_expected_hits']:.1f}",
                     f"{r['lift']:.2f}"])
    st.append(table(rows, [1.8, 2.1, 2.3, 2.1, 2.1, 1.9, 2.4, 1.3], numeric_cols=(1, 2, 3, 4, 5, 6, 7)))
    st += [Spacer(1, 6),
           figure("model_capacity.png", 13.5,
                  "Figure 5. Churners found by the model-ranked list (split by complaint status) against the "
                  "expected number for a random list of the same size."),
           P(f"At the predefined 10% budget the list holds {c10['churners_found']} of {sp['test_churners']} "
             f"churners against {c10['random_expected_hits']:.1f} expected at random (precision "
             f"{pct(c10['precision_at_k'])}, {ci(c10['precision_ci95_low'], c10['precision_ci95_high'])}). "
             f"Most of them complained and would be handled anyway. With an equal budget of {eb['k']} reviews, "
             f"the model finds {eb['model_hits']} churners against {eb['complaints_only_hits']} for a "
             f"complaints-only list, so the gain there is small. The real added value is the "
             f"{c10['non_complainers_reviewed']} non-complainers on the 10% list: {c10['found_without_complaint']} "
             f"of them churned ({pct(dc['non_complainer_rate_on_list'])}, "
             f"{ci(*dc['non_complainer_rate_ci95'])}) against {pct(dc['non_complainer_base_rate'])} for all test "
             f"non-complainers. No tied score block crosses any cut-off, so the counts do not depend on the "
             f"tie-break seed.")]

    st += [CondPageBreak(6 * cm), P("8. Recommendations", "h1")]
    st += bullets([
        "<b>Keep handling complaints first.</b> Complaints are the strongest single signal (Q1).",
        "<b>Add the model's top 10% as a small pilot</b>, focused on the non-complainers it adds, together with "
        "a watch list of low-usage customers (Q2) and first-year, pay-as-you-go customers (Q3).",
        "<b>Run the pilot as a randomized test.</b> Within the flagged non-complainers, randomly assign "
        "<i>contacted</i> or <i>not contacted</i>, compare the share still active three months later, and "
        "measure the list's precision only in the not-contacted group.",
        f"<b>Stop or rebuild if</b> the non-complainers on the list do not churn clearly more often than "
        f"non-complainers in general (here the lower bound {pct(dc['non_complainer_rate_ci95'][0])} exceeds "
        f"{pct(dc['non_complainer_base_rate'])}), if precision@10% is not clearly above the churn rate (here "
        f"{pct(dc['precision_at_10pct_ci95_low'])} vs {pct(dc['test_prevalence'])}), or if the customer mix "
        f"shifts, for example contractual customers above twice their current share of "
        f"{pct(contract_share)}."])

    st += [P("9. Limitations and uncertainty", "h1")]
    st += bullets([
        f"<b>Small test set.</b> Only {sp['test_churners']} test churners, so intervals are wide (recall "
        f"{pct(m['recall_ci95'][0])}–{pct(m['recall_ci95'][1])}). The intervals assume independent rows; repeated "
        f"profiles make them slightly optimistic. Results come from one split.",
        "<b>Association, not causation.</b> Neither the analysis nor the simulation shows that contacting a "
        "customer changes the outcome; only the randomized pilot can.",
        "<b>Generalization.</b> One provider, data published in 2020, no dates or IDs. The holdout is "
        "cross-sectional, not a test on a later cohort.",
        f"<b>Data quality.</b> {s2['exact_repeats_beyond_first']} exact repeats and a few odd combinations were "
        f"kept and flagged; {sp['mixed_label_groups']} identical input profiles have both outcomes, so no model can "
        f"classify all of them correctly."])

    st += [P("10. Conclusion", "h1"),
           P(f"Complaints are a strong but incomplete signal: {pct(q1n['churned'] / churn_all)} of churners had "
             "no recorded complaint in months 1–9. Many made few calls. A single, leakage-safe Logistic Regression "
             f"beats the majority reference and ranks churners about {c10['lift']:.0f} times better than random at "
             f"a 10% budget, but at its default threshold it misses most quiet churners. It is best used as a "
             f"ranking for a small, randomized pilot, not as an automatic decision rule.")]

    st += [CondPageBreak(4 * cm), P("References", "h1")]
    refs = [
        "Iranian Churn [Dataset] (2020). UCI Machine Learning Repository. https://doi.org/10.24432/C5JW3Z. "
        "Licence: CC BY 4.0.",
        "Pedregosa, F. et al. (2011). Scikit-learn: Machine learning in Python. <i>Journal of Machine Learning "
        "Research</i>, 12, 2825–2830.",
        "McKinney, W. (2010). Data structures for statistical computing in Python. <i>Proceedings of the 9th "
        "Python in Science Conference</i>, 56–61.",
        "Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. <i>Computing in Science &amp; "
        "Engineering</i>, 9(3), 90–95.",
        "Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. "
        "<i>Journal of the American Statistical Association</i>, 22(158), 209–212.",
    ]
    st += [P(r, "ref") for r in refs]
    st.append(P("All numbers in this report are generated from the executed notebook ChurnLens.ipynb "
                "(outputs/results.json).", "caption"))
    return st


def page_decor(canvas, doc):
    canvas.saveState()
    canvas.setFont(REG, 7.8)
    canvas.setFillColor(INK_2)
    canvas.drawString(2 * cm, 1.2 * cm, "ChurnLens · CSE322 Big Data Analytics 1")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.5)
    canvas.line(2 * cm, 1.55 * cm, A4[0] - 2 * cm, 1.55 * cm)
    canvas.restoreState()


def build(path: Path, public: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                            bottomMargin=2.1 * cm, title="ChurnLens: which customers would a complaints-only "
                            "strategy miss?", author="ChurnLens team" if public else "CSE322 project team",
                            subject="CSE322 Big Data Analytics 1 final project report")
    doc.build(build_story(public), onFirstPage=page_decor, onLaterPages=page_decor)
    print(f"Wrote {path.name}")


if __name__ == "__main__":
    build(ROOT / "submission" / "ChurnLens_Report.pdf", public=False)
    build(ROOT / "reports" / "ChurnLens_Report_public.pdf", public=True)
