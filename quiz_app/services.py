import yt_dlp


def get_video_info(url: str) -> dict:
    with yt_dlp.YoutubeDL({}) as ydl:
        info = ydl.extract_info(url, download=False)
        return ydl.sanitize_info(info)