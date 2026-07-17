from typing import Any

import pandas as pd
import requests
import streamlit as st


# ---------------------------------------------------------
# Page configuration
# ---------------------------------------------------------

st.set_page_config(
    page_title="Employee Attrition Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

API_URL = "https://dosn36.app.n8n.cloud/webhook-test/employee-attrition"


# ---------------------------------------------------------
# Custom styling
# ---------------------------------------------------------

st.markdown(
    """
    <style>
        .stApp {
            background-color: #F5F7FB;
        }

        .block-container {
            max-width: 1450px;
            padding-top: 1.5rem;
            padding-bottom: 3rem;
        }

        .dashboard-header {
            background: linear-gradient(
                120deg,
                #172554 0%,
                #1D4ED8 60%,
                #3B82F6 100%
            );
            padding: 2rem 2.2rem;
            border-radius: 20px;
            color: white;
            margin-bottom: 1.5rem;
            box-shadow: 0 12px 30px rgba(30, 64, 175, 0.18);
        }

        .dashboard-header h1 {
            margin: 0;
            font-size: 2.15rem;
            font-weight: 750;
            color: white;
        }

        .dashboard-header p {
            margin: 0.6rem 0 0 0;
            color: #DBEAFE;
            font-size: 1rem;
        }

        .section-card {
            background-color: white;
            padding: 1.3rem 1.5rem;
            border: 1px solid #E5EAF2;
            border-radius: 16px;
            margin-bottom: 1rem;
            box-shadow: 0 5px 18px rgba(15, 23, 42, 0.04);
        }

        .section-title {
            font-size: 1.05rem;
            font-weight: 700;
            color: #172033;
            margin-bottom: 0.15rem;
        }

        .section-description {
            font-size: 0.86rem;
            color: #6B7280;
            margin-bottom: 0.8rem;
        }

        .risk-card {
            background-color: white;
            border: 1px solid #E5EAF2;
            border-radius: 16px;
            padding: 1.3rem;
            min-height: 135px;
            box-shadow: 0 5px 18px rgba(15, 23, 42, 0.04);
        }

        .risk-card-label {
            font-size: 0.82rem;
            color: #64748B;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04rem;
        }

        .risk-card-value {
            color: #172033;
            font-size: 1.6rem;
            font-weight: 750;
            margin-top: 0.45rem;
        }

        .risk-high {
            border-left: 6px solid #DC2626;
        }

        .risk-moderate {
            border-left: 6px solid #D97706;
        }

        .risk-low {
            border-left: 6px solid #16A34A;
        }

        .factor-item {
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 0.8rem 1rem;
            margin-bottom: 0.65rem;
            color: #334155;
        }

        div.stButton > button {
            width: 100%;
            min-height: 3rem;
            border-radius: 10px;
            font-weight: 700;
        }

        div[data-testid="stForm"] {
            border: none;
            padding: 0;
        }

        [data-testid="stSidebar"] {
            background-color: #172554;
        }

        [data-testid="stSidebar"] * {
            color: white;
        }

        [data-testid="stSidebar"] .stCaption {
            color: #BFDBFE;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------
# Supporting functions
# ---------------------------------------------------------

def scale_label(value: int) -> str:
    labels = {
        1: "1 — Low",
        2: "2 — Medium",
        3: "3 — High",
        4: "4 — Very High",
    }
    return labels[value]


def education_label(value: int) -> str:
    labels = {
        1: "1 — Below College",
        2: "2 — College",
        3: "3 — Bachelor",
        4: "4 — Master",
        5: "5 — Doctor",
    }
    return labels[value]


def job_level_label(value: int) -> str:
    labels = {
        1: "1 — Entry Level",
        2: "2 — Junior",
        3: "3 — Mid Level",
        4: "4 — Senior",
        5: "5 — Executive",
    }
    return labels[value]


def stock_option_label(value: int) -> str:
    labels = {
        0: "0 — None",
        1: "1 — Low",
        2: "2 — Medium",
        3: "3 — High",
    }
    return labels[value]


def performance_label(value: int) -> str:
    labels = {
        1: "1 — Low",
        2: "2 — Good",
        3: "3 — Excellent",
        4: "4 — Outstanding",
    }
    return labels[value]


def get_risk_style(risk_level: str) -> tuple[str, str]:
    styles = {
        "High": ("risk-high", "🔴"),
        "Moderate": ("risk-moderate", "🟠"),
        "Low": ("risk-low", "🟢"),
    }

    return styles.get(risk_level, ("", "⚪"))


def call_prediction_api(
    employee_data: dict[str, Any]
) -> dict[str, Any]:
    try:
        response = requests.post(
            API_URL,
            json=employee_data,
            timeout=60,
        )

        response.raise_for_status()
        return response.json()

    except requests.exceptions.Timeout as error:
        raise RuntimeError(
            "The prediction service took too long to respond. "
            "The Render service may be starting."
        ) from error

    except requests.exceptions.ConnectionError as error:
        raise RuntimeError(
            "The dashboard could not connect to the prediction service."
        ) from error

    except requests.exceptions.HTTPError as error:
        try:
            error_detail = response.json()
        except ValueError:
            error_detail = response.text

        raise RuntimeError(
            f"The API rejected the request: {error_detail}"
        ) from error

    except requests.exceptions.RequestException as error:
        raise RuntimeError(
            f"Prediction request failed: {error}"
        ) from error


def display_prediction(result: dict[str, Any]) -> None:
    prediction = result.get("prediction", "Unavailable")
    probability = float(
        result.get("attrition_probability", 0)
    )
    risk_level = result.get("risk_level", "Unavailable")
    summary = result.get("summary", "")
    factors = result.get("top_risk_factors", [])

    risk_class, risk_icon = get_risk_style(risk_level)
    ai_explanation = result.get("ai_explanation", "")
    if ai_explanation:
        st.markdown("### AI-generated explanation")
        st.info(ai_explanation)

    st.markdown("## Prediction result")

    prediction_col, risk_col, probability_col = st.columns(3)

    with prediction_col:
        st.markdown(
            f"""
            <div class="risk-card">
                <div class="risk-card-label">
                    Attrition prediction
                </div>
                <div class="risk-card-value">
                    {prediction}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with risk_col:
        st.markdown(
            f"""
            <div class="risk-card {risk_class}">
                <div class="risk-card-label">
                    Risk level
                </div>
                <div class="risk-card-value">
                    {risk_icon} {risk_level}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with probability_col:
        st.markdown(
            f"""
            <div class="risk-card">
                <div class="risk-card-label">
                    Attrition probability
                </div>
                <div class="risk-card-value">
                    {probability:.2f}%
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("#### Probability indicator")

    progress_value = max(
        0.0,
        min(probability / 100, 1.0)
    )

    st.progress(
        progress_value,
        text=f"Predicted attrition probability: {probability:.2f}%",
    )

    if risk_level == "High":
        st.error(summary, icon="⚠️")
    elif risk_level == "Moderate":
        st.warning(summary, icon="⚠️")
    else:
        st.success(summary, icon="✅")

    st.markdown("### Main contributing risk factors")

    if factors:
        for position, factor in enumerate(factors, start=1):
            st.markdown(
                f"""
                <div class="factor-item">
                    <strong>{position}.</strong> {factor}
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.info(
            "No positive risk factors were returned by the model."
        )

    with st.expander("View technical prediction details"):
        technical_result = {
            "Predicted class": result.get("predicted_class"),
            "Model": result.get("model"),
            "Probability": probability,
        }

        st.json(technical_result)


# ---------------------------------------------------------
# Sidebar
# ---------------------------------------------------------

with st.sidebar:
    st.title("HR Analytics")
    st.caption("Employee retention decision-support dashboard")

    st.divider()

    st.markdown("### Dashboard purpose")
    st.write(
        "Enter an employee profile to estimate attrition risk "
        "using the deployed machine learning model."
    )

    st.divider()

    st.markdown("### Risk interpretation")
    st.markdown(
        """
        **Low:** Below 30%  
        **Moderate:** 30%–59.99%  
        **High:** 60% and above
        """
    )

    st.divider()

    st.caption(
        "Predictions support HR decision-making and should not be "
        "used as the sole basis for employment decisions."
    )


# ---------------------------------------------------------
# Header
# ---------------------------------------------------------

st.markdown(
    """
    <div class="dashboard-header">
        <h1>Employee Attrition Analytics Dashboard</h1>
        <p>
            Assess employee attrition risk and identify the main
            factors influencing the model's prediction.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------
# Input form
# ---------------------------------------------------------

with st.form("employee_prediction_form"):
    st.markdown("## Employee profile")

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "Personal & role",
            "Compensation & work",
            "Satisfaction",
            "Experience",
        ]
    )

    with tab1:
        st.markdown(
            """
            <div class="section-title">
                Personal and employment information
            </div>
            <div class="section-description">
                Basic employee background and current work position.
            </div>
            """,
            unsafe_allow_html=True,
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            age = st.number_input(
                "Age",
                min_value=18,
                max_value=70,
                value=35,
            )

            gender = st.selectbox(
                "Gender",
                ["Female", "Male"],
            )

            marital_status = st.selectbox(
                "Marital status",
                ["Single", "Married", "Divorced"],
            )

            education = st.selectbox(
                "Education level",
                options=[1, 2, 3, 4, 5],
                index=2,
                format_func=education_label,
            )

        with col2:
            department = st.selectbox(
                "Department",
                [
                    "Research & Development",
                    "Sales",
                    "Human Resources",
                ],
            )

            job_role = st.selectbox(
                "Job role",
                [
                    "Healthcare Representative",
                    "Human Resources",
                    "Laboratory Technician",
                    "Manager",
                    "Manufacturing Director",
                    "Research Director",
                    "Research Scientist",
                    "Sales Executive",
                    "Sales Representative",
                ],
            )

            job_level = st.selectbox(
                "Job level",
                options=[1, 2, 3, 4, 5],
                format_func=job_level_label,
            )

            education_field = st.selectbox(
                "Education field",
                [
                    "Human Resources",
                    "Life Sciences",
                    "Marketing",
                    "Medical",
                    "Other",
                    "Technical Degree",
                ],
            )

        with col3:
            business_travel = st.selectbox(
                "Business travel",
                [
                    "Non-Travel",
                    "Travel_Rarely",
                    "Travel_Frequently",
                ],
                index=1,
            )

            distance_from_home = st.number_input(
                "Distance from home",
                min_value=1,
                max_value=100,
                value=10,
                help="Distance recorded using the dataset's unit.",
            )

            overtime = st.selectbox(
                "Works overtime",
                ["No", "Yes"],
            )

            num_companies_worked = st.number_input(
                "Previous companies worked",
                min_value=0,
                max_value=20,
                value=2,
            )

    with tab2:
        st.markdown(
            """
            <div class="section-title">
                Compensation and work indicators
            </div>
            <div class="section-description">
                Pay, work rates, benefits and performance information.
            </div>
            """,
            unsafe_allow_html=True,
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            monthly_income = st.number_input(
                "Monthly income",
                min_value=0,
                value=5000,
                step=100,
            )

            monthly_rate = st.number_input(
                "Monthly rate",
                min_value=0,
                value=15000,
                step=100,
            )

            daily_rate = st.number_input(
                "Daily rate",
                min_value=0,
                value=800,
            )

        with col2:
            hourly_rate = st.number_input(
                "Hourly rate",
                min_value=0,
                value=65,
            )

            percent_salary_hike = st.number_input(
                "Salary increase (%)",
                min_value=0,
                max_value=100,
                value=14,
            )

            stock_option_level = st.selectbox(
                "Stock option level",
                options=[0, 1, 2, 3],
                format_func=stock_option_label,
            )

        with col3:
            performance_rating = st.selectbox(
                "Performance rating",
                options=[1, 2, 3, 4],
                index=2,
                format_func=performance_label,
            )

            training_times_last_year = st.number_input(
                "Training sessions last year",
                min_value=0,
                max_value=20,
                value=2,
            )

    with tab3:
        st.markdown(
            """
            <div class="section-title">
                Employee satisfaction indicators
            </div>
            <div class="section-description">
                Ratings use the original dataset's four-point scale.
            </div>
            """,
            unsafe_allow_html=True,
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            environment_satisfaction = st.selectbox(
                "Environment satisfaction",
                options=[1, 2, 3, 4],
                index=2,
                format_func=scale_label,
            )

            job_satisfaction = st.selectbox(
                "Job satisfaction",
                options=[1, 2, 3, 4],
                index=2,
                format_func=scale_label,
            )

        with col2:
            relationship_satisfaction = st.selectbox(
                "Relationship satisfaction",
                options=[1, 2, 3, 4],
                index=2,
                format_func=scale_label,
            )

            work_life_balance = st.selectbox(
                "Work-life balance",
                options=[1, 2, 3, 4],
                index=2,
                format_func=scale_label,
            )

        with col3:
            job_involvement = st.selectbox(
                "Job involvement",
                options=[1, 2, 3, 4],
                index=2,
                format_func=scale_label,
            )

    with tab4:
        st.markdown(
            """
            <div class="section-title">
                Employment experience
            </div>
            <div class="section-description">
                Career length, tenure, promotion and manager history.
            </div>
            """,
            unsafe_allow_html=True,
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            total_working_years = st.number_input(
                "Total working years",
                min_value=0,
                max_value=60,
                value=10,
            )

            years_at_company = st.number_input(
                "Years at company",
                min_value=0,
                max_value=60,
                value=5,
            )

        with col2:
            years_in_current_role = st.number_input(
                "Years in current role",
                min_value=0,
                max_value=60,
                value=3,
            )

            years_since_last_promotion = st.number_input(
                "Years since last promotion",
                min_value=0,
                max_value=60,
                value=2,
            )

        with col3:
            years_with_current_manager = st.number_input(
                "Years with current manager",
                min_value=0,
                max_value=60,
                value=3,
            )

    st.markdown("---")

    submitted = st.form_submit_button(
        "Analyse attrition risk",
        type="primary",
        use_container_width=True,
    )


# ---------------------------------------------------------
# Prediction request
# ---------------------------------------------------------

if submitted:
    validation_errors = []

    if years_at_company > total_working_years:
        validation_errors.append(
            "Years at company cannot exceed total working years."
        )

    if years_in_current_role > years_at_company:
        validation_errors.append(
            "Years in the current role cannot exceed years at company."
        )

    if years_since_last_promotion > years_at_company:
        validation_errors.append(
            "Years since the last promotion cannot exceed years at company."
        )

    if years_with_current_manager > years_at_company:
        validation_errors.append(
            "Years with the current manager cannot exceed years at company."
        )

    if validation_errors:
        for message in validation_errors:
            st.error(message)

    else:
        employee_data = {
            "Age": age,
            "BusinessTravel": business_travel,
            "DailyRate": daily_rate,
            "Department": department,
            "DistanceFromHome": distance_from_home,
            "Education": education,
            "EducationField": education_field,
            "EnvironmentSatisfaction":
                environment_satisfaction,
            "Gender": gender,
            "HourlyRate": hourly_rate,
            "JobInvolvement": job_involvement,
            "JobLevel": job_level,
            "JobRole": job_role,
            "JobSatisfaction": job_satisfaction,
            "MaritalStatus": marital_status,
            "MonthlyIncome": monthly_income,
            "MonthlyRate": monthly_rate,
            "NumCompaniesWorked": num_companies_worked,
            "OverTime": overtime,
            "PercentSalaryHike": percent_salary_hike,
            "PerformanceRating": performance_rating,
            "RelationshipSatisfaction":
                relationship_satisfaction,
            "StockOptionLevel": stock_option_level,
            "TotalWorkingYears": total_working_years,
            "TrainingTimesLastYear":
                training_times_last_year,
            "WorkLifeBalance": work_life_balance,
            "YearsAtCompany": years_at_company,
            "YearsInCurrentRole": years_in_current_role,
            "YearsSinceLastPromotion":
                years_since_last_promotion,
            "YearsWithCurrManager":
                years_with_current_manager,
        }

        with st.spinner(
            "Analysing the employee profile..."
        ):
            try:
                prediction_result = call_prediction_api(
                    employee_data
                )

                st.session_state["prediction_result"] = (
                    prediction_result
                )

                st.session_state["employee_profile"] = (
                    employee_data
                )

            except RuntimeError as error:
                st.error(str(error))


# ---------------------------------------------------------
# Persist prediction after Streamlit reruns
# ---------------------------------------------------------

if "prediction_result" in st.session_state:
    st.divider()

    display_prediction(
        st.session_state["prediction_result"]
    )

    with st.expander("View submitted employee profile"):
        profile_df = pd.DataFrame(
            [
                st.session_state[
                    "employee_profile"
                ]
            ]
        )

        st.dataframe(
            profile_df,
            use_container_width=True,
            hide_index=True,
        )