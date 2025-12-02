import tkinter as tk
from tkinter import ttk, messagebox
import threading
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
import yt_dlp
import os


# ---------- SPOTIFY CONFIG ----------
SPOTIFY_CLIENT_ID = "3c01e1c3361b4d29b71922b3c9dc7acf"
SPOTIFY_CLIENT_SECRET = "40bcf2266486477486e8de6b668fbd4a"

sp = spotipy.Spotify(
    auth_manager=SpotifyClientCredentials(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET,
    )
)


# ---------- CORE FUNCTIONS ----------
def get_spotify_tracks(playlist_url):
    try:
        playlist_id = playlist_url.split("/")[-1].split("?")[0]
        results = sp.playlist_tracks(playlist_id)
        
        tracks = []
        for item in results["items"]:
            track = item["track"]
            name = track["name"]
            artist = track["artists"][0]["name"]
            tracks.append(f"{name} {artist}")

        return tracks
    except Exception as e:
        return None


def search_youtube(query):
    """Use yt_dlp's ytsearch1 to find the first YouTube result and return its URL."""
    ydl_opts = {'quiet': True, 'skip_download': True}
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            info = ydl.extract_info(f"ytsearch1:{query}", download=False)
            if not info:
                return None
            entry = info.get("entries", [None])[0]
            if not entry:
                return None
            return entry.get("webpage_url") or entry.get("url")
        except Exception:
            return None


def download_mp3(url, filename):
    if not os.path.exists("downloads"):
        os.makedirs("downloads")

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': f"downloads/{filename}.%(ext)s",
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'quiet': True
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])


# ---------- MAIN LOGIC ----------
def start_download():
    playlist_url = url_entry.get().strip()
    if playlist_url == "":
        messagebox.showerror("Error", "Please enter a playlist URL")
        return

    status_label.config(text="Extracting playlist songs...")
    progress_bar["value"] = 0

    threading.Thread(target=process_playlist, args=(playlist_url,), daemon=True).start()


def process_playlist(url):
    tracks = get_spotify_tracks(url)
    
    if tracks is None:
        status_label.config(text="Error reading playlist!")
        return
    
    total = len(tracks)
    step = 100 / total

    for i, track in enumerate(tracks):
        # update status in main thread
        app.after(0, lambda t=track: status_label.config(text=f"Downloading: {t}"))

        youtube_url = search_youtube(track)
        if not youtube_url:
            app.after(0, lambda t=track: status_label.config(text=f"Search failed for: {t}"))
            # advance progress even if failed
            app.after(0, lambda s=step: progress_bar.config(value=progress_bar["value"] + s))
            continue

        download_mp3(youtube_url, track)

        # update progress bar in main thread
        app.after(0, lambda s=step: progress_bar.config(value=progress_bar["value"] + s))

    app.after(0, lambda: status_label.config(text="Download complete! Files saved in /downloads folder"))
    app.after(0, lambda: messagebox.showinfo("Done", "All songs downloaded successfully!"))


# ---------- UI SETUP ----------
app = tk.Tk()
app.title("Playlist to MP3 Downloader")
app.geometry("600x300")

title_label = ttk.Label(app, text="Spotify/Apple Playlist → MP3 Downloader", font=("Arial", 16))
title_label.pack(pady=10)

url_entry = ttk.Entry(app, width=60)
url_entry.pack(pady=10)
url_entry.insert(0, "Enter playlist URL here")

download_button = ttk.Button(app, text="Start Download", command=start_download)
download_button.pack(pady=10)

progress_bar = ttk.Progressbar(app, length=500, mode="determinate")
progress_bar.pack(pady=20)

status_label = ttk.Label(app, text="", font=("Arial", 12))
status_label.pack()

app.mainloop()
