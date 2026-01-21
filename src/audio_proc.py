import os
import math
import whisper
from pydub import AudioSegment
from datetime import timedelta

def normalize_audio(input_path: str, output_path: str, target_lufs: float = -14.0):
    """
    Normalizes audio to a target dBFS (approximating LUFS for simple use cases).
    """
    print(f"[Audio] Loading {input_path}...")
    audio = AudioSegment.from_file(input_path)
    
    # Calculate gain needed
    # Note: pydub's dBFS is not exactly LUFS, but it's a standard proxy for "loudness" in Python
    # without external binary dependencies like ffmpeg-normalize.
    change_in_dBFS = target_lufs - audio.dBFS
    
    print(f"[Audio] Current Level: {audio.dBFS:.2f} dBFS. Target: {target_lufs}. Applying gain: {change_in_dBFS:.2f} dB")
    
    normalized_audio = audio.apply_gain(change_in_dBFS)
    
    # Ensure output directory exists
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Export
    # using format="mp3" and specific bitrate if needed, but defaulting to source quality or config
    normalized_audio.export(output_path, format="mp3")
    print(f"[Audio] Normalized audio saved to {output_path}")

def format_timestamp(seconds: float) -> str:
    """Converts seconds (float) to SRT timestamp format: HH:MM:SS,mmm"""
    td = timedelta(seconds=seconds)
    total_seconds = int(td.total_seconds())
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    millis = int((seconds - total_seconds) * 1000)
    
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"

def generate_subtitles(audio_path: str, output_srt_path: str, model_size: str = "base"):
    """
    Transcribes audio using OpenAI Whisper and saves as SRT.
    """
    print(f"[Whisper] Loading model '{model_size}'...")
    model = whisper.load_model(model_size)
    
    print(f"[Whisper] Transcribing {audio_path}...")
    # fp16=False allows running on CPU without warnings if GPU isn't available
    result = model.transcribe(audio_path, fp16=False)
    
    print(f"[Whisper] Writing subtitles to {output_srt_path}...")
    os.makedirs(os.path.dirname(output_srt_path), exist_ok=True)
    
    with open(output_srt_path, "w", encoding="utf-8") as srt_file:
        for i, segment in enumerate(result["segments"]):
            start = format_timestamp(segment["start"])
            end = format_timestamp(segment["end"])
            text = segment["text"].strip()
            
            # SRT Format:
            # 1
            # 00:00:00,000 --> 00:00:05,000
            # Hello world
            
            srt_file.write(f"{i + 1}\n")
            srt_file.write(f"{start} --> {end}\n")
            srt_file.write(f"{text}\n\n")
    
    print(f"[Whisper] Subtitle generation complete.")
