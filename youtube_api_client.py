# youtube_api_client.py

from googleapiclient.discovery import build
import pandas as pd

YOUTUBE_API_SERVICE_NAME = "youtube"
YOUTUBE_API_VERSION = "v3"


def build_youtube_service(api_key: str):
    """Initializes and returns the YouTube API service."""
    if not api_key:
        raise ValueError("API Key cannot be empty.")
    try:
        return build(
            YOUTUBE_API_SERVICE_NAME,
            YOUTUBE_API_VERSION,
            developerKey=api_key
        )
    except Exception as e:
        raise ConnectionError(f"Failed to build YouTube service: {e}")


def get_upload_playlist_id(youtube_service, channel_id: str) -> str:
    """Fetches the channel's 'Uploads' playlist ID."""
    request = youtube_service.channels().list(
        part="contentDetails",
        id=channel_id
    )
    response = request.execute()

    if not response.get('items'):
        raise ValueError("Channel ID not found or invalid.")

    return response['items'][0]['contentDetails']['relatedPlaylists']['uploads']


def get_video_ids(youtube_service, playlist_id: str, max_results: int = 10) -> list[str]:
    """Fetches a list of video IDs from the uploads playlist."""
    video_ids: list[str] = []
    next_page_token = None

    while True:
        remaining = max_results - len(video_ids)
        if remaining <= 0:
            break

        request = youtube_service.playlistItems().list(
            part="contentDetails",
            playlistId=playlist_id,
            maxResults=min(50, remaining),  # Max 50 per call
            pageToken=next_page_token
        )
        response = request.execute()

        for item in response.get('items', []):
            video_ids.append(item['contentDetails']['videoId'])
            if len(video_ids) >= max_results:
                break

        next_page_token = response.get('nextPageToken')

        if not next_page_token or len(video_ids) >= max_results:
            break

    return video_ids


def get_video_stats(youtube_service, video_ids: list[str]) -> pd.DataFrame:
    """
    Fetches title, views, likes, comments, and upload date for a list of video IDs.
    Returns a Pandas DataFrame.
    """
    if not video_ids:
        return pd.DataFrame()

    video_data: list[dict] = []
    chunk_size = 50  # YouTube API limits to 50 IDs per call

    for i in range(0, len(video_ids), chunk_size):
        batch_ids = video_ids[i:i + chunk_size]
        ids_string = ','.join(batch_ids)

        request = youtube_service.videos().list(
            part="snippet,statistics",
            id=ids_string
        )
        response = request.execute()

        for item in response.get('items', []):
            stats = item.get('statistics', {})
            snippet = item.get('snippet', {})

            title = snippet.get('title', 'N/A')
            views = int(stats.get('viewCount', 0))
            likes = int(stats.get('likeCount', 0))
            comments = int(stats.get('commentCount', 0))
            upload_date = snippet.get('publishedAt', 'N/A').split('T')[0]

            video_data.append({
                'Video ID': item.get('id', ''),
                'Title': title,
                'Views': views,
                'Likes': likes,
                'Comments': comments,
                'Upload Date': upload_date
            })

    df = pd.DataFrame(video_data)

    if not df.empty:
        df['Views'] = df['Views'].astype(int)
        df['Likes'] = df['Likes'].astype(int)
        df['Comments'] = df['Comments'].astype(int)

    return df


def convert_df_to_csv(df: pd.DataFrame) -> bytes:
    """Converts a Pandas DataFrame to CSV bytes (UTF-8)."""
    return df.to_csv(index=False).encode('utf-8')


def get_channel_overview(youtube_service, channel_id: str) -> dict:
    """
    Fetches basic channel information and statistics for summary in reports.
    Returns a simple dict with key stats.
    """
    request = youtube_service.channels().list(
        part="snippet,statistics",
        id=channel_id
    )
    response = request.execute()

    if not response.get('items'):
        raise ValueError("Channel ID not found or invalid.")

    item = response['items'][0]
    snippet = item.get('snippet', {})
    stats = item.get('statistics', {})

    hidden_subs = stats.get("hiddenSubscriberCount")
    subscriber_count = None
    # If subscriber counts are not hidden, include them
    if hidden_subs in (False, "False", 0, "0", None) and "subscriberCount" in stats:
        subscriber_count = int(stats["subscriberCount"])

    overview = {
        "title": snippet.get("title", "N/A"),
        "description": snippet.get("description", "N/A"),
        "country": snippet.get("country", "N/A"),
        "view_count": int(stats.get("viewCount", 0)),
        "subscriber_count": subscriber_count,
        "video_count": int(stats.get("videoCount", 0))
    }

    return overview
