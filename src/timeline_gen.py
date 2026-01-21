import os
import json
import random
from pydub import AudioSegment

# Available effects defined in visual_effect.py
VIDEO_EFFECTS = ["zoom_in", "zoom_out", "pan_left", "pan_right", "pan_up", "pan_down"]

def get_audio_duration(audio_path):
    """Returns audio duration in seconds."""
    audio = AudioSegment.from_file(audio_path)
    return audio.duration_seconds

def align_script_to_audio(script_path, audio_path):
    """
    Reads an existing script and rescales slide durations proportionally 
    to match the exact duration of the provided audio file.
    """
    print(f"[Timeline] Aligning script to match audio duration...")
    
    if not os.path.exists(script_path):
        print(f"[Timeline] Error: Script not found at {script_path}")
        return False

    try:
        target_duration = get_audio_duration(audio_path)
    except Exception as e:
        print(f"[Timeline] Error reading audio: {e}")
        return False

    with open(script_path, 'r', encoding='utf-8') as f:
        script = json.load(f)

    if not script:
        print("[Timeline] Script is empty.")
        return False

    # Calculate current total duration of the script
    current_total = sum(item.get('duration', 0) for item in script)
    
    if current_total == 0:
        print("[Timeline] Script has 0 duration, falling back to equal distribution.")
        # If script has 0 duration (maybe just filenames), we can't scale proportionally.
        # Fallback to generating fresh timings for these entries.
        count = len(script)
        per_slide = target_duration / count
        current_time = 0.0
        for item in script:
            item['start_time'] = round(current_time, 2)
            item['duration'] = round(per_slide, 2)
            current_time += per_slide
            # Fix last slide rounding
        script[-1]['duration'] = round(target_duration - script[-1]['start_time'], 3)
    else:
        # Calculate ratio
        ratio = target_duration / current_total
        print(f"[Timeline] Scaling script by factor of {ratio:.4f} (Old: {current_total:.2f}s -> New: {target_duration:.2f}s)")
        
        current_time = 0.0
        for i, item in enumerate(script):
            old_duration = item.get('duration', 0)
            new_duration = old_duration * ratio
            
            item['start_time'] = round(current_time, 2)
            # Adjust last slide to be exact
            if i == len(script) - 1:
                item['duration'] = round(target_duration - current_time, 3)
            else:
                item['duration'] = round(new_duration, 2)
            
            current_time += item['duration']

    # Save back
    with open(script_path, 'w', encoding='utf-8') as f:
        json.dump(script, f, indent=2)
        
    print(f"[Timeline] Script synced and saved to {script_path}")
    return True

def generate_script(audio_path, slides_dir, output_path):
    """
    Generates a script.json automatically by distributing slides evenly across audio duration.
    """
    print(f"[Timeline] Generating automated script from {slides_dir}...")
    
    # 1. Get Audio Duration
    try:
        duration = get_audio_duration(audio_path)
        print(f"[Timeline] Audio Duration: {duration:.2f}s")
    except Exception as e:
        print(f"[Timeline] Error reading audio: {e}")
        return None
    
    # 2. Get Slides
    if not os.path.exists(slides_dir):
        print(f"[Timeline] Slides directory not found: {slides_dir}")
        return None

    valid_exts = ('.png', '.jpg', '.jpeg', '.bmp', '.webp')
    # Sort slides to ensure order (01.png, 02.png, etc.)
    slides = sorted([f for f in os.listdir(slides_dir) if f.lower().endswith(valid_exts)])
    
    count = len(slides)
    if count == 0:
        print(f"[Timeline] No images found in {slides_dir}")
        return None
        
    print(f"[Timeline] Found {count} slides. Each will display for approx {duration/count:.2f}s")
    
    # 3. Calculate timing
    # Distribute time evenly
    per_slide_duration = duration / count
    
    script = []
    current_time = 0.0
    
    for i, slide in enumerate(slides):
        # Pick a random effect to make it dynamic
        effect = random.choice(VIDEO_EFFECTS)
        
        # Last slide takes remaining time to ensure exact match
        if i == count - 1:
            slide_duration = duration - current_time
        else:
            slide_duration = per_slide_duration

        entry = {
            "id": i + 1,
            "slide": slide,
            "start_time": round(current_time, 2),
            "duration": round(slide_duration, 2),
            "effect": effect,
            "description": f"Auto-generated for slide {i+1}"
        }
        script.append(entry)
        current_time += slide_duration
        
    # 4. Save
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(script, f, indent=2)
        
    print(f"[Timeline] Automated script saved to {output_path}")
    return script
