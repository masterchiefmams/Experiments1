import streamlit as st
import matplotlib.pyplot as plt
import math
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

# --- Streamlit Config (must be first Streamlit call) ---
st.set_page_config(page_title="Ectopic Pregnancy Risk Calculator", layout="centered")
st.title("⚕️ Ectopic Pregnancy Risk Calculator")

st.markdown(
    """
This tool estimates the probability of an ectopic pregnancy based on clinical features and lab results.

**Note:** This is for educational and decision-support purposes only. It is NOT a substitute for clinical judgment.
"""
)

# --- Input form to submit all fields together ---
with st.form("inputs"):
    st.header("Patient Information")
    age = st.number_input("Maternal age (years)", min_value=10, max_value=60, value=30, help="Patient age in years")
    gest_age = st.number_input("Gestational age (weeks)", min_value=3, max_value=12, value=7, help="Estimated gestational age")

    st.header("Symptoms")
    vag_bleed = st.checkbox("Vaginal bleeding")
    ab_pain = st.checkbox("Abdominal pain")
    dizzy = st.checkbox("Dizzy spells")

    st.header("Laboratory Results")
    hcg1 = st.number_input("Serum HCG at presentation (mIU/mL)", min_value=0.0, value=0.0, format="%.1f")
    hcg2 = st.number_input("Serum HCG 48h later (mIU/mL)", min_value=0.0, value=0.0, format="%.1f")
    prog = st.number_input("Serum progesterone at presentation (ng/mL)", min_value=0.0, value=0.0, format="%.2f")

    st.header("Medical History")
    pid = st.checkbox("Previous PID (pelvic inflammatory disease)")
    surg = st.checkbox("Previous pelvic surgery")
    prev_ep = st.checkbox("Previous ectopic pregnancy")

    submitted = st.form_submit_button("Calculate risk")

if not submitted:
    st.info("Complete the form and click 'Calculate risk' to see the estimate.")
    st.stop()

# --- HCG Calculations (safe) ---
hcg_slope_flag = False
hcg_change = None
expected_hcg2 = None

if hcg1 > 0:
    expected_hcg2 = hcg1 * 2.0  # Simple expected doubling over 48h (approx)
    if hcg2 > 0:
        # percent change relative to baseline
        hcg_change = (hcg2 - hcg1) / hcg1 * 100.0
        # Abnormal if increase is less than 63% over 48h (commonly used clinical threshold)
        hcg_slope_flag = hcg_change < 63.0
else:
    # when baseline HCG is zero, we can't compute expected doubling/percent change
    expected_hcg2 = None
    hcg_change = None
    hcg_slope_flag = False

# --- Logistic Regression Risk Calculation (stable) ---
# Note: this is a toy model for demonstration; validate clinically before use.
logit = -4.0
logit += 0.02 * float(age)
logit += -0.1 * float(gest_age)
logit += 0.5 if vag_bleed else 0.0
logit += 0.8 if ab_pain else 0.0
logit += 0.3 if dizzy else 0.0
logit += 1.2 if hcg_slope_flag else 0.0
logit += 1.0 if (prog < 10.0) else 0.0
logit += 0.6 if pid else 0.0
logit += 0.4 if surg else 0.0
logit += 1.5 if prev_ep else 0.0

# clamp logit to avoid overflow in exp()
LN_MAX = 700
if logit > LN_MAX:
    prob = 1.0
elif logit < -LN_MAX:
    prob = 0.0
else:
    prob = 1.0 / (1.0 + math.exp(-logit))

# --- Risk Category ---
if prob < 0.2:
    risk_category = "Low"
    color = "green"
elif prob < 0.5:
    risk_category = "Moderate"
    color = "orange"
else:
    risk_category = "High"
    color = "red"

st.subheader(f"Estimated probability of ectopic pregnancy: {prob*100:.1f}%")
st.markdown(f"**Risk category:** <span style='color:{color};font-weight:600'>{risk_category}</span>", unsafe_allow_html=True)

# --- HCG Trend Plot with Expected Doubling ---
if hcg1 > 0 and hcg2 > 0:
    st.subheader("HCG Trend with Expected Doubling")
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.plot([0, 48], [hcg1, hcg2], marker='o', color='blue', linewidth=2, label="Actual HCG")
    ax.plot([0, 48], [hcg1, expected_hcg2], marker='o', color='green', linestyle='--', label="Expected HCG (doubling)")
    ax.set_xlabel("Hours since presentation")
    ax.set_ylabel("Serum HCG (mIU/mL)")
    ax.set_title("HCG Trend Comparison")
    ax.grid(True)
    ax.legend()
    fig.tight_layout()
    if hcg_slope_flag:
        st.warning(f"HCG rise is abnormal (<63%). HCG changed by {hcg_change:.1f}% over 48h.")
    st.pyplot(fig)
else:
    st.info("HCG trend plot requires both HCG1 and HCG2 > 0.")

# --- Automated Clinical Recommendations ---
st.subheader("Clinical Recommendations")
if risk_category == "Low":
    st.info("Low risk: Routine follow-up as clinically appropriate.")
elif risk_category == "Moderate":
    st.warning("Moderate risk: Repeat HCG in 48h and consider early transvaginal ultrasound.")
else:
    st.error("High risk: Urgent ultrasound and consider referral to a specialist.")

if hcg_slope_flag:
    st.error("Abnormal HCG rise detected (<63% increase). Escalate evaluation and consider earlier imaging.")

# --- PDF Report Generation (safe) ---
def create_pdf():
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 50, "Ectopic Pregnancy Risk Report")

    c.setFont("Helvetica", 12)
    c.drawString(50, height - 80, f"Maternal age: {age} years")
    c.drawString(50, height - 100, f"Gestational age: {gest_age} weeks")
    c.drawString(50, height - 120, "Symptoms: " + ", ".join(
        [s for s, present in [("Vaginal bleeding", vag_bleed), ("Abdominal pain", ab_pain), ("Dizzy spells", dizzy)] if present]
    ) or "None")
    c.drawString(50, height - 140, f"Lab Results: HCG1: {hcg1:.1f}, HCG2: {hcg2:.1f}")
    c.drawString(50, height - 160, f"Progesterone: {prog:.2f} ng/mL")
    c.drawString(50, height - 180, "Medical History: " + ", ".join(
        [h for h, present in [("PID", pid), ("Pelvic surgery", surg), ("Previous ectopic", prev_ep)] if present]
    ) or "None")

    # HCG change line (safe fallback)
    if hcg_change is None:
        hcg_change_str = "N/A"
    else:
        hcg_change_str = f"{hcg_change:.1f}%"
    expected_str = f"{expected_hcg2:.1f}" if expected_hcg2 is not None else "N/A"
    c.drawString(50, height - 200, f"HCG change (48h): {hcg_change_str}, Expected HCG after 48h: {expected_str}")

    c.drawString(50, height - 220, f"Estimated probability of ectopic pregnancy: {prob*100:.1f}%")
    c.drawString(50, height - 240, f"Risk category: {risk_category}")
    c.drawString(50, height - 260, "Clinical Recommendations:")

    if risk_category == "Low":
        c.drawString(60, height - 280, "Routine follow-up.")
    elif risk_category == "Moderate":
        c.drawString(60, height - 280, "Repeat HCG in 48h, consider early ultrasound.")
    else:
        c.drawString(60, height - 280, "Urgent ultrasound; consider specialist referral.")

    if hcg_slope_flag:
        c.drawString(60, height - 300, "Abnormal HCG rise detected (<63%). Escalate evaluation.")

    # Footer/disclaimer
    c.setFont("Helvetica-Oblique", 9)
    c.drawString(50, 40, "This report is for educational/support purposes only and is not a definitive diagnosis.")
    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer

st.header("Download Report")
if st.button("Generate PDF Report"):
    try:
        pdf = create_pdf()
        st.download_button(
            label="Download PDF",
            data=pdf,
            file_name="ectopic_pregnancy_risk_report.pdf",
            mime="application/pdf",
        )
    except Exception as e:
        st.error(f"Failed to generate PDF report: {e}")
