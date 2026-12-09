import urllib.request
import zipfile
import io
import shutil
import sys

URL = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"

def download_and_extract():
    print(f"Downloading static FFmpeg from {URL}...")
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw_zip = resp.read()
        found_ffmpeg = False
        found_ffprobe = False
        with zipfile.ZipFile(io.BytesIO(raw_zip)) as zipped:
            for info in zipped.infolist():
                if info.filename.endswith("ffmpeg.exe"):
                    print("Extracting ffmpeg.exe...")
                    with zipped.open(info) as src, open("ffmpeg.exe", "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    found_ffmpeg = True
                elif info.filename.endswith("ffprobe.exe"):
                    print("Extracting ffprobe.exe...")
                    with zipped.open(info) as src, open("ffprobe.exe", "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    found_ffprobe = True
        if not (found_ffmpeg and found_ffprobe):
            raise RuntimeError(f"Could not find both ffmpeg.exe and ffprobe.exe inside archive from {URL}")
        print("Success! Static binaries are ready.")
    except Exception as e:
        print(f"Failed to download FFmpeg: {e}")
        sys.exit(1)

if __name__ == "__main__":
    download_and_extract()
