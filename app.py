"""
app.py - Main Streamlit web application for the NSS Volunteer Hours Logger.

Provides 6 interactive pages:
1. Dashboard
2. Add Activity
3. Activity History
4. Analytics
5. Export Reports
6. Certificate
"""

from datetime import date
import html
import re
from typing import Any, Dict, List

import pandas as pd
import plotly.express as px
import streamlit as st

from activities import (
    ACTIVITY_TYPES,
    TARGET_HOURS,
    activities_to_dataframe,
    calculate_volunteer_summary,
    filter_activities,
    get_sample_activities,
    prepare_csv_bytes,
    prepare_export_dataframe,
    summarize_by_activity_type,
    validate_activity_input,
)
from certificate import generate_certificate_pdf
from database import (
    add_activity,
    clear_all_activities,
    delete_activity,
    get_all_activities,
    get_student_profile,
    init_db,
    insert_activities_bulk,
    save_student_profile,
    update_activity,
)

# Page configuration must be the first Streamlit command.
st.set_page_config(
    page_title="NSS Volunteer Hours Logger",
    page_icon="🤝",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize the SQLite database automatically on startup.
init_db()

# Color palette for Plotly charts (blue, teal, and green shades).
CHART_COLORS = [
    "#1D4ED8",
    "#059669",
    "#0284C7",
    "#10B981",
    "#2563EB",
    "#0D9488",
    "#3B82F6",
    "#16A34A",
]


def inject_custom_css() -> None:
    """Apply a clean blue, white, and green theme across cards and banners."""
    st.markdown(
        """
        <style>
        .main-header {
            background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 60%, #059669 100%);
            padding: 1.4rem 1.75rem;
            border-radius: 14px;
            color: #FFFFFF;
            margin-bottom: 1.25rem;
            box-shadow: 0 4px 14px rgba(30, 58, 138, 0.16);
        }
        .main-header h1 {
            margin: 0;
            font-size: 1.85rem;
            font-weight: 700;
            color: #FFFFFF;
        }
        .main-header p {
            margin: 0.35rem 0 0 0;
            font-size: 0.98rem;
            color: #E0F2FE;
        }
        .metric-card {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 5px solid #2563EB;
            border-radius: 12px;
            padding: 1rem 1.15rem;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05);
            margin-bottom: 0.75rem;
        }
        .metric-card.green-accent {
            border-left-color: #059669;
        }
        .metric-label {
            font-size: 0.84rem;
            font-weight: 600;
            color: #475569;
            text-transform: uppercase;
            letter-spacing: 0.03em;
            margin-bottom: 0.3rem;
        }
        .metric-value {
            font-size: 1.65rem;
            font-weight: 700;
            color: #0F172A;
            line-height: 1.2;
        }
        .metric-subtext {
            font-size: 0.82rem;
            color: #64748B;
            margin-top: 0.25rem;
        }
        .status-badge {
            display: inline-block;
            padding: 0.28rem 0.75rem;
            border-radius: 999px;
            font-size: 0.85rem;
            font-weight: 700;
        }
        .status-eligible {
            background-color: #DCFCE7;
            color: #166534;
            border: 1px solid #86EFAC;
        }
        .status-not-eligible {
            background-color: #DBEAFE;
            color: #1E40AF;
            border: 1px solid #93C5FD;
        }
        .section-card {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 1.2rem 1.35rem;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
            margin-bottom: 1rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header(title: str, subtitle: str) -> None:
    """Render a consistent top gradient banner for each page."""
    st.markdown(
        f"""
        <div class="main-header">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(
    label: str,
    value: str,
    subtext: str = "",
    green_accent: bool = False,
) -> None:
    """Render a styled KPI metric card."""
    accent_class = "green-accent" if green_accent else ""
    st.markdown(
        f"""
        <div class="metric-card {accent_class}">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-subtext">{subtext}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar(summary: Dict[str, Any]) -> str:
    """Render the navigation sidebar, live progress widget, and demo controls."""
    with st.sidebar:
        st.markdown("## 🤝 NSS Hours Logger")
        st.caption("National Service Scheme • 120-Hour Tracker")
        st.divider()

        page = st.radio(
            "Navigation",
            options=[
                "🏠 Dashboard",
                "➕ Add Activity",
                "📋 Activity History",
                "📊 Analytics",
                "📥 Export Reports",
                "🎓 Certificate",
            ],
            label_visibility="collapsed",
        )

        st.divider()
        st.markdown("### 🎯 Goal Progress")
        st.progress(summary["progress_ratio"])
        st.write(
            f"**{summary['total_hours']:.1f} / {int(TARGET_HOURS)} hrs** "
            f"({summary['completion_percentage']:.1f}%)"
        )
        if summary["is_eligible"]:
            st.success("Status: Eligible for Certificate")
        else:
            st.info(f"Status: Not Eligible ({summary['remaining_hours']:.1f} hrs left)")

        st.divider()
        with st.expander("🧪 Demo / Sample Data", expanded=False):
            st.caption(
                "Load realistic sample activities for demonstration. "
                "Sample records are added only when you click below."
            )
            if st.button("Load Sample Activities", width="stretch"):
                inserted = insert_activities_bulk(get_sample_activities())
                st.success(f"Added {inserted} sample activities (95.0 hours).")
                st.rerun()

            st.markdown("---")
            confirm_clear = st.checkbox(
                "Confirm deleting all records",
                key="confirm_clear_all",
            )
            if st.button(
                "Clear All Records",
                type="secondary",
                disabled=not confirm_clear,
                width="stretch",
            ):
                deleted_count = clear_all_activities()
                st.session_state["confirm_clear_all"] = False
                st.warning(f"Cleared {deleted_count} recorded activities.")
                st.rerun()

    return page


def render_dashboard_page(
    activities: List[Dict[str, Any]],
    summary: Dict[str, Any],
) -> None:
    """Page 1: Dashboard with metrics, 120-hour progress, and recent activities."""
    render_header(
        "🏠 NSS Volunteer Dashboard",
        "Track your National Service Scheme volunteer hours, milestone progress, and recent activities.",
    )

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_metric_card(
            "Completed Hours",
            f"{summary['total_hours']:.1f} hrs",
            f"Out of {int(TARGET_HOURS)} required hours",
        )
    with col2:
        render_metric_card(
            "Remaining Hours",
            f"{summary['remaining_hours']:.1f} hrs",
            "Target reached!" if summary["is_eligible"] else "Needed for certificate",
            green_accent=summary["is_eligible"],
        )
    with col3:
        render_metric_card(
            "Activities Completed",
            str(summary["total_activities"]),
            "Logged volunteer events",
        )
    with col4:
        badge_class = (
            "status-eligible" if summary["is_eligible"] else "status-not-eligible"
        )
        st.markdown(
            f"""
            <div class="metric-card {'green-accent' if summary['is_eligible'] else ''}">
                <div class="metric-label">Certificate Status</div>
                <div style="margin: 0.45rem 0;">
                    <span class="status-badge {badge_class}">
                        {summary['eligibility_status']}
                    </span>
                </div>
                <div class="metric-subtext">Minimum {int(TARGET_HOURS)} hrs required</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("### 📈 120-Hour Certificate Progress")
    prog_col1, prog_col2 = st.columns([4, 1])
    with prog_col1:
        st.progress(summary["progress_ratio"])
    with prog_col2:
        st.markdown(f"**{summary['completion_percentage']:.1f}% Complete**")

    if summary["is_eligible"]:
        st.success(summary["encouraging_message"])
    else:
        st.info(summary["encouraging_message"])

    st.markdown("### 🕒 Recent Volunteer Activities")
    if not activities:
        st.info(
            "No volunteer activities recorded yet. Head over to **Add Activity** "
            "to log your first event, or load demo data from the sidebar."
        )
        return

    recent_df = prepare_export_dataframe(activities[:5])
    st.dataframe(recent_df, width="stretch", hide_index=True)

    # Quick summary by type on the dashboard for immediate visibility.
    type_summary = summarize_by_activity_type(activities)
    if not type_summary.empty:
        st.markdown("### 🗂️ Hours by Activity Type")
        fig = px.bar(
            type_summary,
            x="Activity Type",
            y="Total Hours",
            text="Total Hours",
            color="Activity Type",
            color_discrete_sequence=CHART_COLORS,
        )
        fig.update_traces(texttemplate="%{text:.1f}h", textposition="outside")
        fig.update_layout(
            showlegend=False,
            xaxis_title="",
            yaxis_title="Hours",
            height=340,
            margin=dict(t=30, b=20, l=20, r=20),
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
        )
        st.plotly_chart(fig, width="stretch")


def render_add_activity_page(summary: Dict[str, Any]) -> None:
    """Page 2: Add Activity form with input validation and SQLite persistence."""
    render_header(
        "➕ Add Volunteer Activity",
        "Record a new NSS volunteer activity. All entries are saved permanently in SQLite.",
    )

    left_col, right_col = st.columns([2, 1])

    with left_col:
        with st.form("add_activity_form", clear_on_submit=False):
            activity_name = st.text_input(
                "Activity Name *",
                placeholder="e.g., Campus Cleanliness Drive",
                max_chars=120,
            )
            col_date, col_type = st.columns(2)
            with col_date:
                activity_date = st.date_input(
                    "Activity Date *",
                    value=date.today(),
                )
            with col_type:
                activity_type = st.selectbox(
                    "Activity Type *",
                    options=ACTIVITY_TYPES,
                )

            hours = st.number_input(
                "Number of Volunteer Hours *",
                min_value=0.0,
                max_value=240.0,
                value=2.0,
                step=0.5,
                format="%.1f",
                help="Enter a positive number of hours (e.g., 2.5).",
            )
            description = st.text_area(
                "Description",
                placeholder="Describe your role, location, and impact...",
                max_chars=1000,
                height=110,
            )

            submitted = st.form_submit_button(
                "Save Volunteer Activity",
                type="primary",
                width="stretch",
            )

            if submitted:
                is_valid, errors, cleaned = validate_activity_input(
                    activity_name=activity_name,
                    activity_date=activity_date,
                    activity_type=activity_type,
                    hours=hours,
                    description=description,
                )
                if not is_valid:
                    for err in errors:
                        st.error(err)
                elif cleaned is not None:
                    new_id = add_activity(
                        activity_name=cleaned["activity_name"],
                        activity_date=cleaned["activity_date"],
                        activity_type=cleaned["activity_type"],
                        hours=cleaned["hours"],
                        description=cleaned["description"],
                    )
                    st.session_state["last_added_msg"] = (
                        f"Saved '{cleaned['activity_name']}' ({cleaned['hours']:.1f} hrs) "
                        f"as Activity #{new_id}."
                    )
                    st.rerun()

        if "last_added_msg" in st.session_state:
            st.success(st.session_state.pop("last_added_msg"))

    with right_col:
        st.markdown("#### 📌 Current Progress")
        render_metric_card(
            "Total Hours Logged",
            f"{summary['total_hours']:.1f} hrs",
            f"{summary['remaining_hours']:.1f} hrs remaining for 120-hour goal",
            green_accent=summary["is_eligible"],
        )
        st.markdown("#### ✅ Guidelines")
        st.markdown(
            """
            - Enter a clear, descriptive **Activity Name**.
            - Choose the accurate **Activity Date** and **Category**.
            - Hours must be strictly **greater than 0** (negative or zero hours are rejected).
            - Include key outcomes in the **Description** for future reporting.
            """
        )


def render_activity_history_page(activities: List[Dict[str, Any]]) -> None:
    """Page 3: View, search, filter, edit, and delete recorded activities."""
    render_header(
        "📋 Activity History",
        "Search, filter, update, or remove your recorded NSS volunteer activities.",
    )

    if "history_feedback" in st.session_state:
        msg_type, msg_text = st.session_state.pop("history_feedback")
        if msg_type == "success":
            st.success(msg_text)
        else:
            st.warning(msg_text)

    if not activities:
        st.info(
            "No activities found in the database. Use **Add Activity** to record one."
        )
        return

    df = activities_to_dataframe(activities)
    min_date = df["parsed_date"].dropna().min()
    max_date = df["parsed_date"].dropna().max()

    st.markdown("### 🔍 Search & Filter")
    f_col1, f_col2, f_col3, f_col4 = st.columns([2, 2, 1, 1])
    with f_col1:
        search_query = st.text_input(
            "Search by name or description",
            placeholder="Type keywords...",
        )
    with f_col2:
        selected_types = st.multiselect(
            "Filter by activity type",
            options=ACTIVITY_TYPES,
            placeholder="All activity types",
        )
    with f_col3:
        start_date = st.date_input("From date", value=min_date)
    with f_col4:
        end_date = st.date_input("To date", value=max_date)

    if start_date > end_date:
        st.error("'From date' cannot be after 'To date'.")
        return

    filtered_df = filter_activities(
        df=df,
        search_query=search_query,
        selected_types=selected_types,
        start_date=start_date,
        end_date=end_date,
    )

    filtered_hours = float(filtered_df["hours"].sum()) if not filtered_df.empty else 0.0
    st.caption(
        f"Showing **{len(filtered_df)}** of **{len(df)}** activities "
        f"(Filtered Total: **{filtered_hours:.1f} hrs**)"
    )

    if filtered_df.empty:
        st.warning("No activities match your current search and filter criteria.")
    else:
        display_df = filtered_df[
            ["id", "activity_name", "activity_date", "activity_type", "hours", "description"]
        ].rename(
            columns={
                "id": "ID",
                "activity_name": "Activity Name",
                "activity_date": "Date",
                "activity_type": "Activity Type",
                "hours": "Hours",
                "description": "Description",
            }
        )
        st.dataframe(display_df, width="stretch", hide_index=True)

    st.divider()
    st.markdown("### ✏️ Edit or Delete an Activity")

    selectable_activities = (
        filtered_df.to_dict("records") if not filtered_df.empty else activities
    )
    activity_map = {
        int(item["id"]): item for item in selectable_activities
    }
    selected_id = st.selectbox(
        "Select an activity to modify",
        options=list(activity_map.keys()),
        format_func=lambda aid: (
            f"#{aid} — {activity_map[aid]['activity_name']} "
            f"({activity_map[aid]['activity_date']}, {float(activity_map[aid]['hours']):.1f} hrs)"
        ),
    )
    selected_item = activity_map[selected_id]

    edit_tab, delete_tab = st.tabs(["✏️ Edit Activity", "🗑️ Delete Activity"])

    with edit_tab:
        with st.form(f"edit_form_{selected_id}"):
            new_name = st.text_input(
                "Activity Name *",
                value=selected_item["activity_name"],
                max_chars=120,
            )
            e_col1, e_col2 = st.columns(2)
            with e_col1:
                parsed_current_date = date.fromisoformat(selected_item["activity_date"])
                new_date = st.date_input("Activity Date *", value=parsed_current_date)
            with e_col2:
                type_idx = (
                    ACTIVITY_TYPES.index(selected_item["activity_type"])
                    if selected_item["activity_type"] in ACTIVITY_TYPES
                    else 0
                )
                new_type = st.selectbox(
                    "Activity Type *",
                    options=ACTIVITY_TYPES,
                    index=type_idx,
                )

            new_hours = st.number_input(
                "Volunteer Hours *",
                min_value=0.0,
                max_value=240.0,
                value=float(selected_item["hours"]),
                step=0.5,
                format="%.1f",
            )
            new_desc = st.text_area(
                "Description",
                value=selected_item["description"],
                max_chars=1000,
            )

            if st.form_submit_button("Update Activity", type="primary"):
                is_valid, errors, cleaned = validate_activity_input(
                    activity_name=new_name,
                    activity_date=new_date,
                    activity_type=new_type,
                    hours=new_hours,
                    description=new_desc,
                )
                if not is_valid:
                    for err in errors:
                        st.error(err)
                elif cleaned is not None:
                    updated = update_activity(
                        activity_id=selected_id,
                        activity_name=cleaned["activity_name"],
                        activity_date=cleaned["activity_date"],
                        activity_type=cleaned["activity_type"],
                        hours=cleaned["hours"],
                        description=cleaned["description"],
                    )
                    if updated:
                        st.session_state["history_feedback"] = (
                            "success",
                            f"Updated Activity #{selected_id} ('{cleaned['activity_name']}').",
                        )
                        st.rerun()
                    else:
                        st.error("Could not find the selected record to update.")

    with delete_tab:
        st.warning(
            f"You are about to permanently delete **#{selected_id} — "
            f"{selected_item['activity_name']}** "
            f"({selected_item['activity_date']}, {float(selected_item['hours']):.1f} hrs)."
        )
        confirm_delete = st.checkbox(
            "I confirm I want to delete this activity permanently",
            key=f"confirm_del_{selected_id}",
        )
        if st.button(
            "Delete Activity",
            type="primary",
            disabled=not confirm_delete,
        ):
            if delete_activity(selected_id):
                st.session_state["history_feedback"] = (
                    "warning",
                    f"Deleted Activity #{selected_id} ('{selected_item['activity_name']}').",
                )
                st.rerun()
            else:
                st.error("Activity could not be deleted (it may no longer exist).")


def render_analytics_page(
    activities: List[Dict[str, Any]],
    summary: Dict[str, Any],
) -> None:
    """Page 4: Interactive Plotly pie & bar charts and category summary."""
    render_header(
        "📊 Volunteer Analytics",
        "Visualize how your NSS volunteer hours are distributed across different activity types.",
    )

    if not activities:
        st.info(
            "No activity data available yet. Add activities to see interactive charts."
        )
        return

    type_summary = summarize_by_activity_type(activities)
    avg_hours = summary["total_hours"] / summary["total_activities"]
    top_type = type_summary.iloc[0]["Activity Type"]
    top_hours = type_summary.iloc[0]["Total Hours"]

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_metric_card("Total Hours", f"{summary['total_hours']:.1f} hrs")
    with k2:
        render_metric_card("Average / Activity", f"{avg_hours:.1f} hrs")
    with k3:
        render_metric_card(
            "Top Category",
            top_type,
            f"{top_hours:.1f} hrs logged",
            green_accent=True,
        )
    with k4:
        render_metric_card(
            "Categories Covered",
            f"{len(type_summary)} / {len(ACTIVITY_TYPES)}",
            "Distinct NSS activity types",
        )

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown("### 🥧 Distribution by Activity Type")
        pie_fig = px.pie(
            type_summary,
            names="Activity Type",
            values="Total Hours",
            hole=0.4,
            color_discrete_sequence=CHART_COLORS,
        )
        pie_fig.update_traces(
            textposition="inside",
            textinfo="percent+label",
            hovertemplate="<b>%{label}</b><br>Hours: %{value:.1f}<br>Share: %{percent}<extra></extra>",
        )
        pie_fig.update_layout(
            height=420,
            margin=dict(t=20, b=20, l=10, r=10),
            paper_bgcolor="#FFFFFF",
        )
        st.plotly_chart(pie_fig, width="stretch")

    with chart_col2:
        st.markdown("### 📊 Hours Comparison Across Types")
        bar_fig = px.bar(
            type_summary,
            x="Activity Type",
            y="Total Hours",
            text="Total Hours",
            color="Activity Type",
            color_discrete_sequence=CHART_COLORS,
        )
        bar_fig.update_traces(
            texttemplate="%{text:.1f} hrs",
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Total Hours: %{y:.1f}<extra></extra>",
        )
        bar_fig.update_layout(
            showlegend=False,
            xaxis_title="Activity Type",
            yaxis_title="Total Hours",
            height=420,
            margin=dict(t=30, b=20, l=20, r=20),
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
        )
        st.plotly_chart(bar_fig, width="stretch")

    st.markdown("### 📋 Total Hours Breakdown Table")
    breakdown_df = type_summary.copy()
    breakdown_df["Share (%)"] = (
        (breakdown_df["Total Hours"] / summary["total_hours"]) * 100
    ).round(1)
    st.dataframe(breakdown_df, width="stretch", hide_index=True)


def render_export_page(
    activities: List[Dict[str, Any]],
    summary: Dict[str, Any],
) -> None:
    """Page 5: Preview and export recorded volunteer activities as CSV."""
    render_header(
        "📥 Export Volunteer Reports",
        "Download your complete NSS volunteer activity log as a spreadsheet-ready CSV file.",
    )

    if not activities:
        st.info(
            "There are no recorded activities to export yet. "
            "Add an activity first or load sample data from the sidebar."
        )
        return

    c1, c2 = st.columns(2)
    with c1:
        render_metric_card("Records Ready to Export", str(summary["total_activities"]))
    with c2:
        render_metric_card(
            "Total Volunteer Hours",
            f"{summary['total_hours']:.1f} hrs",
            green_accent=True,
        )

    export_df = prepare_export_dataframe(activities)
    csv_bytes = prepare_csv_bytes(activities)
    filename = f"nss_volunteer_activities_{date.today().isoformat()}.csv"

    st.download_button(
        label="⬇️ Download Activities as CSV",
        data=csv_bytes,
        file_name=filename,
        mime="text/csv",
        type="primary",
    )

    st.markdown("### 👀 Export Preview")
    st.dataframe(export_df, width="stretch", hide_index=True)


def render_certificate_page(summary: Dict[str, Any]) -> None:
    """Page 6: Check 120-hour eligibility and generate downloadable PDF certificate."""
    render_header(
        "🎓 NSS Volunteer Certificate",
        "Verify your 120-hour eligibility and download your official PDF certificate.",
    )

    st.markdown("### ✅ Eligibility Check")
    e_col1, e_col2, e_col3 = st.columns(3)
    with e_col1:
        render_metric_card("Completed Hours", f"{summary['total_hours']:.1f} hrs")
    with e_col2:
        render_metric_card("Required Hours", f"{int(TARGET_HOURS)} hrs")
    with e_col3:
        render_metric_card(
            "Remaining Hours",
            f"{summary['remaining_hours']:.1f} hrs",
            green_accent=summary["is_eligible"],
        )

    st.progress(summary["progress_ratio"])

    if not summary["is_eligible"]:
        st.session_state.pop("generated_cert_pdf", None)
        st.error(f"Status: **{summary['eligibility_status']}**")
        st.info(
            f"You have completed **{summary['total_hours']:.1f} hours**. "
            f"Complete **{summary['remaining_hours']:.1f} more hours** to unlock "
            "NSS Volunteer Certificate generation."
        )
        return

    st.success(
        f"Status: **{summary['eligibility_status']}** — "
        f"You have completed {summary['total_hours']:.1f} hours!"
    )

    profile = get_student_profile()
    st.markdown("### 📝 Certificate Details")
    with st.form("certificate_form"):
        student_name = st.text_input(
            "Student Full Name *",
            value=profile["student_name"],
            placeholder="e.g., Aarav Sharma",
            max_chars=100,
        )
        college_name = st.text_input(
            "College / Institution Name *",
            value=profile["college_name"],
            placeholder="e.g., National Institute of Technology",
            max_chars=150,
        )
        generate_clicked = st.form_submit_button(
            "Generate NSS Certificate PDF",
            type="primary",
            width="stretch",
        )

    if generate_clicked:
        clean_student = student_name.strip()
        clean_college = college_name.strip()
        if not clean_student or not clean_college:
            st.error("Please enter both your Student Name and College Name.")
        else:
            save_student_profile(clean_student, clean_college)
            try:
                pdf_bytes = generate_certificate_pdf(
                    student_name=clean_student,
                    college_name=clean_college,
                    total_hours=summary["total_hours"],
                )
                st.session_state["generated_cert_pdf"] = pdf_bytes
                st.session_state["generated_cert_student"] = clean_student
                st.session_state["generated_cert_college"] = clean_college
                st.session_state["generated_cert_hours"] = summary["total_hours"]
                st.success("Your NSS Volunteer Certificate PDF is ready for download!")
            except ValueError as exc:
                st.error(str(exc))

    if (
        "generated_cert_pdf" in st.session_state
        and st.session_state.get("generated_cert_hours") == summary["total_hours"]
    ):
        cert_student = st.session_state["generated_cert_student"]
        cert_college = st.session_state["generated_cert_college"]
        safe_slug = re.sub(r"[^A-Za-z0-9_-]+", "_", cert_student).strip("_") or "Student"
        pdf_filename = f"NSS_Volunteer_Certificate_{safe_slug}.pdf"

        st.markdown(
            f"""
            <div class="section-card">
                <strong>Certificate Preview Summary</strong><br/>
                • <b>Heading:</b> NSS Volunteer Certificate<br/>
                • <b>Student Name:</b> {html.escape(cert_student)}<br/>
                • <b>College Name:</b> {html.escape(cert_college)}<br/>
                • <b>Completed Hours:</b> {summary['total_hours']:.1f} hrs<br/>
                • <b>Date of Issue:</b> {date.today().strftime('%B %d, %Y')}<br/>
                • <b>Signatories:</b> NSS Programme Officer &amp; Principal
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.download_button(
            label="📄 Download Certificate PDF",
            data=st.session_state["generated_cert_pdf"],
            file_name=pdf_filename,
            mime="application/pdf",
            type="primary",
        )


def main() -> None:
    """Application entry point."""
    inject_custom_css()
    activities = get_all_activities()
    summary = calculate_volunteer_summary(activities)

    selected_page = render_sidebar(summary)

    if selected_page == "🏠 Dashboard":
        render_dashboard_page(activities, summary)
    elif selected_page == "➕ Add Activity":
        render_add_activity_page(summary)
    elif selected_page == "📋 Activity History":
        render_activity_history_page(activities)
    elif selected_page == "📊 Analytics":
        render_analytics_page(activities, summary)
    elif selected_page == "📥 Export Reports":
        render_export_page(activities, summary)
    elif selected_page == "🎓 Certificate":
        render_certificate_page(summary)


if __name__ == "__main__":
    main()
