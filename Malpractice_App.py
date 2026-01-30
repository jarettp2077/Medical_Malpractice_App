import streamlit as st
from datetime import datetime, date


# Mapping dictionaries
employed_map = {"A": "Employed", "B": "Self-Employed"}
field_map = {"A": "Psychiatric", "B": "Family Practice", "C": "Pediatrics", "D": "Obstetrics", "E": "All Else"}
limits_map = {"A": "$100K/$300K", "B": "$500K/$1M", "C": "$1M/$3M", "D": "$2M/$4M"}
parttime_map = {"A": "Part-Time", "B": "Full-Time"}
deductible_map = {"A": "None", "B": "$1000", "C": "$5000"}
rep_factors_map = {"A": "12 Months", "B": "24 Months", "C": "36 Months", "D": "48 Months", "E": "60 Months", "F": "No Extended Reporting"}

# Helper functions
def clean_currency(val):
    #Convert inputs like '$3,000' or '3,000' to float
    try:
        return float(val.replace("$", "").replace(",", "").strip())
    #Prevents program from breaking when string is entered into box
    except (ValueError, AttributeError):
        return 0.0

def calculate_premium(employed_q, field_q, parttime_q, territory_q, policy_start, cumulative_loss_q, 
                      cont_Edu_q, licenses_q, work_place_q, limits_q, deductible_q, rep_factors_q, group_credit_q):
    
    # Base rate
    base = 2500 if employed_q == "A" else 3000
    
    # Specialty factor
    specialty = {"A":0.8, "B":1.0, "C":1.1, "D":1.3, "E":1.05}[field_q]
    
    # Part-time factor
    parttime = 0.5 if parttime_q == "A" else 1.0
    
    # Territory factor
    territory = {1:0.8, 2:1, 3:1.25, 4:1.5}[territory_q]
    
    # Maturity factor
    years_effective = max(0,((date.today() - policy_start).days / 365.25))
    if years_effective < 1: maturity = 0.2
    elif years_effective < 2: maturity = 0.4
    elif years_effective < 3: maturity = 0.8
    elif years_effective < 4: maturity = 0.9
    elif years_effective < 5: maturity = 0.95
    elif years_effective < 6: maturity = 0.975
    else: maturity = 1
    
    # Claims-free discount
    claims_discount = 0.15 if years_effective >= 3 and cumulative_loss_q <= 5000 else 0
    
    # Schedule rating
    schedule = 0
    if cont_Edu_q >= 15: schedule = schedule - 0.25
    if licenses_q == "YES": schedule = schedule + 0.25
    if work_place_q == "YES": schedule = schedule + 0.25
    schedule = max(min(schedule, 0.25), -0.25)
    
    # Limit factor
    limits = {"A":0.6, "B":0.8, "C":1.0, "D":1.15}[limits_q]
    
    # Deductible
    deductible = {"A":0, "B":0.05, "C":0.08}[deductible_q]
    
    # Extended factor
    extended = {"A":0.94, "B":1.7, "C":2.0, "D":2.25, "E":2.4, "F":0}[rep_factors_q]
    
    # Group credit
    if group_credit_q == 1: group = 0
    elif group_credit_q <= 14: group = 0.05
    else: group = 0.1
    
    # Annual premium rounded after each step
    annual_premium = round(base, 2)
    annual_premium = round(annual_premium * specialty, 2)
    annual_premium = round(annual_premium * parttime, 2)
    annual_premium = round(annual_premium * territory, 2)
    annual_premium = round(annual_premium * (1 - claims_discount), 2)
    annual_premium = round(annual_premium * (1 + schedule), 2)
    annual_premium = round(annual_premium * limits, 2)
    annual_premium = round(annual_premium * (1 - deductible), 2)
    annual_premium = round(annual_premium * maturity, 2)
    annual_premium = round(annual_premium * (1 - group), 2)
    
    annual_premium = max(round(annual_premium), 100)

    # Mature premium for tail calculation
    mature_premium = base * specialty * parttime * territory * limits
    
    tail_premium = mature_premium * extended
    
    tail_premium = round(tail_premium, 2)

        
    return {
        "annual_premium": annual_premium,
        "tail_premium": tail_premium,
        "maturity_factor": maturity,
        "extended_factor": extended
    }

# Streamlit App Header
st.title("Medical Malpractice Premium Calculator")

st.header("Policyholder Information")

# Streamlit Selection Boxes
employed_q = st.selectbox(
    "Employment Status",
    options=employed_map.keys(),
    format_func=employed_map.get
)

field_q = st.selectbox(
    "Medical Specialty",
    options=field_map.keys(),
    format_func=field_map.get
)

parttime_q = st.selectbox(
    "Employment Type",
    options=parttime_map.keys(),
    format_func=parttime_map.get
)

territory_q = st.selectbox(
    "Territory",
    options=[1, 2, 3, 4]
)

policy_start = st.date_input(
    "Policy Effective Date",
    value=date.today()
)

cumulative_loss_input = st.text_input(
    "Cumulative Losses (Past 3 Years, in USD)",
    "$0"
)

cumulative_loss_q = clean_currency(cumulative_loss_input)

# Show warning ONLY if user typed something non-numeric
cleaned = cumulative_loss_input.replace("$", "").replace(",", "").strip()

if cleaned != "" and not cleaned.replace(".", "", 1).isdigit():
    st.caption("Invalid entry detected — defaulted to $0. Please input numbers only.")


cont_Edu_q = st.number_input(
    "Continuing Education Hours (Past 12 Months)",
    # Allows for Jumps of 0.1 but not in Smaller Incriments
    min_value=0.0,
    step = 0.1,
    format='%.1f'
)

licenses_q = st.selectbox(
    "Does policyholder have professional licenses and/or scope of practice in high-risk exposure areas such as invasive surgery or pediatric care?",
    ["YES", "NO"]
)

work_place_q = st.selectbox(
    "Does policyholder work in high-risk workplace settings, such as surgical centers and nursing homes?",
    ["YES", "NO"]
)

limits_q = st.selectbox(
    "Policy Limits (Limits Per Claim/Annual Aggregate)",
    options=limits_map.keys(),
    format_func=limits_map.get
)

deductible_q = st.selectbox(
    "Deductible Per Claim",
    options=deductible_map.keys(),
    format_func=deductible_map.get
)

group_credit_q = st.number_input(
    "Number of Nurses Insured",
    min_value=1,
    step=1
)

rep_factors_ordered = ["F", "A", "B", "C", "D", "E"]
rep_factors_q = st.selectbox(
    "Extended Reporting Option",
    #Ordered So No Extended Factors Is Displayed First
    options=rep_factors_ordered,
    format_func=rep_factors_map.get
)



if st.button("Calculate Premium"):
    results = calculate_premium(
        employed_q, field_q, parttime_q, territory_q, policy_start, cumulative_loss_q,
        cont_Edu_q, licenses_q, work_place_q, limits_q, deductible_q, rep_factors_q, group_credit_q
    )
    
    st.subheader("Premium Results")
    st.write(f"Claims-Made Maturity Factor: {results['maturity_factor']:.3f}")
    st.write(f"Annual Claims-Made Premium: ${results['annual_premium']:,.2f}")
    
    if results["tail_premium"] > 0:
        st.write(f"Extended Reporting Factor: {results['extended_factor']:.3f}")
        st.write(f"Extended Reporting (Tail) Premium: ${results['tail_premium']:,.2f}")
    else:
        st.write("Extended Reporting Coverage: Not Purchased")
