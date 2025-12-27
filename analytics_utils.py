# analytics_utils.py

from datetime import datetime, timedelta
import pandas as pd


def compute_period_summary(df: pd.DataFrame, days: int = 7) -> dict:
    """
    Computes analytics for a given period (last `days` days) from a DataFrame of video stats.
    Expects columns: 'Views', 'Likes', 'Comments', 'Upload Date'.
    """
    summary = {
        "period_days": days,
        "total_videos": 0,
        "total_views": 0,
        "total_likes": 0,
        "total_comments": 0,
        "avg_views": 0,
        "avg_likes": 0,
        "avg_comments": 0,
        "avg_engagement_rate": 0.0,
        "top_by_views": [],
        "top_by_engagement": []
    }

    if df.empty:
        return summary

    df = df.copy()
    # Ensure 'Upload Date' is datetime
    df['Upload Date'] = pd.to_datetime(df['Upload Date'], errors='coerce')

    cutoff_date = datetime.utcnow().date() - timedelta(days=days)
    period_df = df[df['Upload Date'].dt.date >= cutoff_date]

    if period_df.empty:
        return summary

    # Compute engagement rate per video: (Likes + Comments) / Views * 100
    period_df['EngagementRate'] = period_df.apply(
        lambda row: ((row['Likes'] + row['Comments']) / row['Views'] * 100.0) if row['Views'] > 0 else 0.0,
        axis=1
    )

    total_views = int(period_df['Views'].sum())
    total_likes = int(period_df['Likes'].sum())
    total_comments = int(period_df['Comments'].sum())
    total_videos = len(period_df)

    avg_views = int(total_views / total_videos) if total_videos > 0 else 0
    avg_likes = int(total_likes / total_videos) if total_videos > 0 else 0
    avg_comments = int(total_comments / total_videos) if total_videos > 0 else 0
    avg_engagement_rate = float(period_df['EngagementRate'].mean()) if total_videos > 0 else 0.0

    top_by_views_df = period_df.sort_values('Views', ascending=False).head(5)
    top_by_engagement_df = period_df.sort_values('EngagementRate', ascending=False).head(5)

    top_by_views = top_by_views_df[['Title', 'Views', 'Likes', 'Comments', 'Upload Date', 'EngagementRate']].to_dict(orient='records')
    top_by_engagement = top_by_engagement_df[['Title', 'Views', 'Likes', 'Comments', 'Upload Date', 'EngagementRate']].to_dict(orient='records')

    summary.update({
        "total_videos": total_videos,
        "total_views": total_views,
        "total_likes": total_likes,
        "total_comments": total_comments,
        "avg_views": avg_views,
        "avg_likes": avg_likes,
        "avg_comments": avg_comments,
        "avg_engagement_rate": avg_engagement_rate,
        "top_by_views": top_by_views,
        "top_by_engagement": top_by_engagement
    })

    return summary
