import argparse
import yaml
import os
import sys
from src import audio_proc, visual_effect, composer, timeline_gen, pdf_proc

def load_config(config_path="config.yaml"):
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

def find_file_by_extension(directory, extensions):
    """Helper to find the first file matching extensions in a directory."""
    if not os.path.exists(directory):
        return None
    for f in os.listdir(directory):
        ext = os.path.splitext(f)[1].lower()
        if ext in extensions:
            return os.path.join(directory, f)
    return None

def main():
    parser = argparse.ArgumentParser(description="SlideCast-Auto: Project-based Video Generator")
    parser.add_argument("--project", required=True, help="Name of the project folder inside 'projects/' (e.g., 'episode_1')")
    parser.add_argument("--config", default="config.yaml", help="Path to global configuration file")
    
    # Optional flags for forced regeneration
    parser.add_argument("--new-script", action="store_true", help="Force regenerate script.json")
    parser.add_argument("--sync-script", action="store_true", help="Rescale existing script durations")
    parser.add_argument("--reprocess-pdf", action="store_true", help="Force re-extraction of images from PDF")

    args = parser.parse_args()
    config = load_config(args.config)

    # --- Project Path Setup ---
    project_name = args.project
    project_root = os.path.join("projects", project_name)
    
    if not os.path.exists(project_root):
        print(f"[Error] Project folder not found: {project_root}")
        print(f"Please create the folder '{project_root}' and place your audio/pdf there.")
        sys.exit(1)

    print(f"--- SlideCast-Auto: Processing '{project_name}' ---")

    # Define paths inside the project
    slides_dir = os.path.join(project_root, "slides")
    script_path = os.path.join(project_root, "script.json")
    
    # Output goes to a dedicated folder inside output/
    # structure: output/episode_1/output.mp4
    global_output_dir = os.path.join(config['project']['output_dir'], project_name)
    os.makedirs(global_output_dir, exist_ok=True)

    # --- Step 0: PDF Handling (The "PDF to Images" Request) ---
    # Check if we need to process a PDF
    # Priority: 1. If slides folder empty or missing, look for PDF. 2. If --reprocess-pdf flag is set.
    
    slides_exist = os.path.exists(slides_dir) and len(os.listdir(slides_dir)) > 0
    
    if args.reprocess_pdf or not slides_exist:
        pdf_path = find_file_by_extension(project_root, ['.pdf'])
        if pdf_path:
            print("\n--- Step 0: PDF Processing ---")
            success = pdf_proc.extract_slides_from_pdf(pdf_path, slides_dir)
            if not success:
                print("[Error] Failed to process PDF. Exiting.")
                sys.exit(1)
            slides_exist = True
        elif not slides_exist:
            # No PDF and no Slides
            print(f"[Error] No PDF file found in '{project_root}' and no 'slides' folder exists.")
            sys.exit(1)

    # --- Step 1: Audio Processing ---
    print("\n--- Step 1: Audio Processing ---")
    
    # Auto-detect audio in project folder
    audio_exts = ['.mp3', '.m4a', '.wav', '.flac', '.aac', '.ogg']
    raw_audio_path = find_file_by_extension(project_root, audio_exts)
    
    if not raw_audio_path:
        print(f"[Error] No audio file found in '{project_root}'.")
        sys.exit(1)
        
    print(f"[System] Using audio: {raw_audio_path}")

    normalized_audio_path = os.path.join(global_output_dir, "normalized_audio.mp3")
    target_lufs = config['audio'].get('target_lufs', -14.0)
    
    audio_proc.normalize_audio(raw_audio_path, normalized_audio_path, target_lufs)
    
    # Subtitles
    srt_path = os.path.join(global_output_dir, "subtitles.srt")
    if config['subtitles']['enable']:
        if not os.path.exists(srt_path):
            audio_proc.generate_subtitles(normalized_audio_path, srt_path, config['subtitles']['model_size'])
        else:
            print(f"[Whisper] Using existing subtitles: {srt_path}")
    else:
        srt_path = None

    # --- Step 2: Timeline Generation ---
    print("\n--- Step 2: Timeline Generation ---")
    
    should_gen_script = False
    
    if args.new_script or not os.path.exists(script_path):
        should_gen_script = True
        print("[Timeline] Script needs generation.")
    else:
        # Script exists
        if args.sync_script:
            timeline_gen.align_script_to_audio(script_path, normalized_audio_path)
        else:
            print(f"[Timeline] Using existing script: {script_path}")

    if should_gen_script:
        # Generate script based on the slides (which might have just come from PDF)
        generated_script = timeline_gen.generate_script(normalized_audio_path, slides_dir, script_path)
        if not generated_script:
            print("[Error] Failed to generate script.")
            sys.exit(1)

    # --- Step 3: Video Composition ---
    print("\n--- Step 3: Video Composition ---")
    
    final_output = os.path.join(global_output_dir, "output.mp4")
    comp = composer.VideoComposer(config)
    
    try:
        comp.render_video(
            script_path=script_path,
            audio_path=normalized_audio_path,
            srt_path=srt_path,
            output_path=final_output
        )
        print("\n*** Project Finished Successfully ***")
        print(f"Output: {final_output}")
            
    except Exception as e:
        print(f"\n[Error] Composition failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
