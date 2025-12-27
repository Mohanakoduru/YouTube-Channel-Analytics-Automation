# streamlit_app.py

import streamlit as st
import pandas as pd

from youtube_api_client import (
    build_youtube_service,
    get_upload_playlist_id,
    get_video_ids,
    get_video_stats,
    convert_df_to_csv,
    get_channel_overview,
)
from analytics_utils import compute_period_summary
from pdf_report import generate_analytics_report_pdf


# --- Configuration ---
st.set_page_config(
    page_title="YouTube Data Automation Tool",
    page_icon="🎬",
    layout="centered",
    initial_sidebar_state="auto"
)

st.title("🎬 YouTube Data Automation Tool")
st.markdown("---")

# 🔑 Load API Key from Streamlit Secrets
try:
    API_KEY = st.secrets['youtube_api_key']
    st.sidebar.success("🔑 API Key loaded securely.")
except KeyError:
    st.error("🛑 API Key not found. Please ensure `youtube_api_key` is set in `.streamlit/secrets.toml`.")
    st.stop()


# --- Sidebar for Inputs ---
with st.sidebar:
    st.header("⚙️ Configuration")

    channel_id = st.text_input(
        "Target Channel ID",
        value="UC_x5XG1OV2P6uZZ5FSM9Ttw",  # Default to Google Developers for testing
        help="The unique ID of the YouTube channel (starts with 'UC')."
    )

    max_results = st.slider(
        "Max Videos to Fetch (1-50)",
        min_value=1,
        max_value=50,
        value=20,
        help="Number of most recent videos to retrieve from the channel."
    )

    st.markdown("### 📅 Analytics Period")
    period_option = st.selectbox(
        "Select Period",
        ["Last 7 days", "Last 30 days", "Custom (days)"]
    )

    custom_days = 7
    if period_option == "Last 7 days":
        selected_days = 7
    elif period_option == "Last 30 days":
        selected_days = 30
    else:
        custom_days = st.number_input(
            "Custom period in days",
            min_value=1,
            max_value=365,
            value=7,
            help="Number of days back from today to include in analytics."
        )
        selected_days = int(custom_days)

    st.markdown("---")


# --- Main App Section ---
if st.button("🚀 Fetch Data"):
    if not channel_id:
        st.error("🛑 Please enter the **Channel ID**.")
    else:
        with st.spinner(f"Connecting to YouTube API and fetching data for {channel_id}..."):
            try:
                # 1. Build the API Service
                youtube_service = build_youtube_service(API_KEY)
                st.success("✅ API Service connection successful.")

                # 2. Get the Uploads Playlist ID
                playlist_id = get_upload_playlist_id(youtube_service, channel_id)
                st.info(f"➡️ Found uploads playlist ID: `{playlist_id}`")

                # 3. Get Video IDs
                video_ids = get_video_ids(
                    youtube_service,
                    playlist_id,
                    max_results=max_results
                )

                if not video_ids:
                    st.warning("⚠️ No video IDs found for the specified channel and results limit.")
                    st.stop()

                st.info(f"➡️ Found {len(video_ids)} video IDs. Fetching detailed stats...")

                # 4. Get Detailed Stats
                df_data = get_video_stats(youtube_service, video_ids)

                # --- Output Results: Data Table + CSV Download ---
                st.subheader(f"📊 Extracted Data ({len(df_data)} Videos)")
                st.dataframe(df_data, use_container_width=True)

                csv_data = convert_df_to_csv(df_data)
                st.download_button(
                    label="📥 Download Data as CSV",
                    data=csv_data,
                    file_name=f'youtube_stats_{channel_id}.csv',
                    mime='text/csv',
                    key='download-csv'
                )

                # --- Period Analytics Summary ---
                st.markdown("---")
                st.subheader(f"📈 Analytics Summary (Last {selected_days} Days)")

                period_summary = compute_period_summary(df_data, days=selected_days)

                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Videos in period", period_summary['total_videos'])
                with col2:
                    st.metric("Total views", period_summary['total_views'])
                with col3:
                    st.metric(
                        "Avg engagement rate (%)",
                        f"{period_summary['avg_engagement_rate']:.2f}"
                    )

                col4, col5, col6 = st.columns(3)
                with col4:
                    st.metric("Total likes", period_summary['total_likes'])
                with col5:
                    st.metric("Total comments", period_summary['total_comments'])
                with col6:
                    st.metric("Avg views per video", period_summary['avg_views'])

                # --- Simple chart for views in period ---
                # Filter DataFrame for the selected period (same logic as in analytics_utils)
                if period_summary['total_videos'] > 0:
                    df_chart = df_data.copy()
                    df_chart['Upload Date'] = pd.to_datetime(df_chart['Upload Date'], errors='coerce')
                    from datetime import datetime, timedelta
                    cutoff_date = datetime.utcnow().date() - timedelta(days=selected_days)
                    df_chart = df_chart[df_chart['Upload Date'].dt.date >= cutoff_date]

                    if not df_chart.empty:
                        df_chart = df_chart.sort_values('Upload Date')
                        st.markdown("#### 📊 Views by Video (in selected period)")
                        chart_df = df_chart[['Title', 'Views']].set_index('Title')
                        st.bar_chart(chart_df)

                # --- Analytics PDF Report ---
                st.markdown("---")
                st.subheader("📄 Download Analytics Report (PDF)")

                try:
                    # Channel overview (title, total views, subs, etc.)
                    channel_overview = get_channel_overview(youtube_service, channel_id)

                    pdf_bytes = generate_analytics_report_pdf(channel_overview, period_summary)

                    st.download_button(
                        label=f"📄 Download {selected_days}-Day Analytics PDF",
                        data=pdf_bytes,
                        file_name=f'analytics_{selected_days}d_{channel_id}.pdf',
                        mime='application/pdf',
                        key='download-pdf'
                    )

                    st.success("✅ Analytics PDF generated successfully.")

                except Exception as e:
                    st.warning(f"Could not generate analytics PDF report: {e}")

            except ValueError as ve:
                st.error(f"🛑 Configuration Error: {ve}")
            except Exception as e:
                st.error(f"🛑 An unexpected API error occurred: {type(e).__name__}: {e}")
