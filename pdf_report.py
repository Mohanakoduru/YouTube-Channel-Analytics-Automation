# pdf_report.py

import io
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def generate_analytics_report_pdf(channel_overview: dict, period_summary: dict) -> bytes:
    """
    Generates a PDF analytics report for a selected period and returns it as bytes.
    """
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)

    width, height = A4
    margin = 50
    y = height - margin

    def write_line(text: str, font_size: int = 12, bold: bool = False, gap: int = 16):
        nonlocal y
        if bold:
            c.setFont("Helvetica-Bold", font_size)
        else:
            c.setFont("Helvetica", font_size)
        c.drawString(margin, y, text)
        y -= gap

    period_days = period_summary.get('period_days', 7)
    avg_er = period_summary.get('avg_engagement_rate', 0.0)

    # Title
    write_line("YouTube Channel Analytics Report", font_size=16, bold=True, gap=24)

    # Report metadata
    write_line(f"Generated on: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}", font_size=10)
    write_line(f"Period: Last {period_days} days", font_size=10, gap=20)

    # Channel overview
    write_line("Channel Overview", font_size=14, bold=True, gap=20)
    write_line(f"Channel: {channel_overview.get('title', 'N/A')}")
    write_line(f"Total Views (Channel): {channel_overview.get('view_count', 0)}")

    subs = channel_overview.get('subscriber_count', None)
    if subs is not None:
        write_line(f"Subscribers: {subs}")
    else:
        write_line("Subscribers: Hidden / Not Available")

    write_line(f"Total Videos (Channel): {channel_overview.get('video_count', 0)}")
    country = channel_overview.get('country', None)
    if country and country != "N/A":
        write_line(f"Country: {country}", gap=20)
    else:
        write_line("", gap=10)

    # Period performance
    write_line("Period Performance", font_size=14, bold=True, gap=20)
    write_line(f"Videos in Period: {period_summary.get('total_videos', 0)}")
    write_line(f"Total Views (period): {period_summary.get('total_views', 0)}")
    write_line(f"Total Likes (period): {period_summary.get('total_likes', 0)}")
    write_line(f"Total Comments (period): {period_summary.get('total_comments', 0)}")
    write_line(f"Average Views per Video: {period_summary.get('avg_views', 0)}")
    write_line(f"Average Likes per Video: {period_summary.get('avg_likes', 0)}")
    write_line(f"Average Comments per Video: {period_summary.get('avg_comments', 0)}")
    write_line(f"Average Engagement Rate: {avg_er:.2f}%", gap=20)

    # Top videos by views
    write_line("Top Videos by Views", font_size=14, bold=True, gap=20)
    top_by_views = period_summary.get('top_by_views', [])
    if not top_by_views:
        write_line("No videos found in the selected period.", gap=20)
    else:
        for idx, vid in enumerate(top_by_views, start=1):
            title = str(vid.get('Title', 'N/A'))
            views = vid.get('Views', 0)
            likes = vid.get('Likes', 0)
            comments = vid.get('Comments', 0)
            upload_date = vid.get('Upload Date', '')
            er = vid.get('EngagementRate', 0.0)

            write_line(f"{idx}. {title}", bold=True)
            write_line(
                f"   Views: {views} | Likes: {likes} | Comments: {comments} | ER: {er:.2f}% | Uploaded: {upload_date}",
                gap=18
            )

            if y < margin + 60:
                c.showPage()
                y = height - margin

    # New page for engagement section if needed
    if y < margin + 120:
        c.showPage()
        y = height - margin

    # Top videos by engagement
    write_line("Top Videos by Engagement Rate", font_size=14, bold=True, gap=20)
    top_by_engagement = period_summary.get('top_by_engagement', [])
    if not top_by_engagement:
        write_line("No videos found in the selected period.", gap=20)
    else:
        for idx, vid in enumerate(top_by_engagement, start=1):
            title = str(vid.get('Title', 'N/A'))
            views = vid.get('Views', 0)
            likes = vid.get('Likes', 0)
            comments = vid.get('Comments', 0)
            upload_date = vid.get('Upload Date', '')
            er = vid.get('EngagementRate', 0.0)

            write_line(f"{idx}. {title}", bold=True)
            write_line(
                f"   Views: {views} | Likes: {likes} | Comments: {comments} | ER: {er:.2f}% | Uploaded: {upload_date}",
                gap=18
            )

            if y < margin + 60:
                c.showPage()
                y = height - margin

    c.showPage()
    c.save()

    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
