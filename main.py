import os
import subprocess
import json
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
import yt_dlp
from pydantic import BaseModel

app = FastAPI()

from fastapi.staticfiles import StaticFiles



DOWNLOAD_DIR = "downloads" 
os.makedirs(DOWNLOAD_DIR, exist_ok=True)
# Output folder for chunks
OUTPUT_DIR = "video_chunks"
os.makedirs(OUTPUT_DIR, exist_ok=True)
app.mount("/downloads", StaticFiles(directory=DOWNLOAD_DIR), name="downloads")
VIDEO_PATH = r"C:\Users\2417766\OneDrive - Cognizant\Desktop\AL_ML_GENAI\movies_split\reeelsGenerator\video_chunks"
# Path to ffmpeg and ffprobe
FFMPEG_PATH = r"C:\Users\2417766\Downloads\ffmpeg\bin\ffmpeg.exe"
FFPROBE_PATH = os.path.join(os.path.dirname(FFMPEG_PATH), "ffprobe.exe")

# Serve chunks as static files
app.mount("/chunks", StaticFiles(directory=OUTPUT_DIR), name="chunks")

def get_video_duration(input_path):
    cmd = [
        FFPROBE_PATH,
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json",
        input_path
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    info = json.loads(result.stdout)
    return float(info["format"]["duration"])

def split_video_ffmpeg(input_path, chunk_duration=30):
    total_seconds = int(get_video_duration(input_path))
    count = 0
    for start in range(0, total_seconds, chunk_duration):
        output_path = os.path.join(OUTPUT_DIR, f"chunk_{count:03d}.mkv")
        command = [
            FFMPEG_PATH,
            "-ss", str(start),
            "-i", input_path,
            "-t", str(chunk_duration),
            "-c:v", "libx264",
            "-c:a", "aac",
            output_path
        ]
        subprocess.run(command, check=True)
        count += 1
    return count

@app.post("/split")
def split_movie():
    print("✅ /split endpoint called from:")
    input_video = r"C:\Users\2417766\Downloads\Atonement_(2007)_Hindi_Dubbed_Movie_1080p_BluRay.mkv"
    chunks = split_video_ffmpeg(input_video, chunk_duration=30)



@app.get("/videos")
def list_videos():
    if os.path.exists(VIDEO_PATH):
        files = [f for f in os.listdir(VIDEO_PATH) if f.endswith(".mkv")]
        return {"files": files}
    return {"error": "Directory not found"}






DOWNLOAD_DIR = r"C:\Users\2417766\OneDrive - Cognizant\Desktop\AL_ML_GENAI\movies_split\reeelsGenerator\downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

class DownloadRequest(BaseModel):
    video_url: str

def download_video(url: str):
    ydl_opts = {
        "outtmpl": os.path.join(DOWNLOAD_DIR, "%(title)s.%(ext)s"),
        "format": "best",
        "nocheckcertificate": True,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
        return {"status": "success", "file_path": filename}
    except Exception as e:
        return {"status": "error", "message": str(e)}



@app.post("/download")
def download_api(request: DownloadRequest):
    result = download_video(request.video_url)
    if result["status"] == "success":
        file_path = result["file_path"]
        if os.path.exists(file_path):
            return {
                "status": "success",
                "filename": os.path.basename(file_path),
                "url": f"/chunks/{os.path.basename(file_path)}"
            }
    return result

