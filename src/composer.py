import ffmpeg
import os
import json
from .visual_effect import VideoEffectGenerator

class VideoComposer:
    def __init__(self, config):
        self.config = config
        self.vfx = VideoEffectGenerator(config)
        self.width = config['video']['width']
        self.height = config['video']['height']
        self.fps = config['video']['fps']

    def _find_image_file(self, requested_path, slide_dir):
        """
        Tries to find the image file. 
        If strict path fails, looks for same filename with different extensions in slide_dir.
        """
        # 1. Try exact match
        if os.path.exists(requested_path):
            return requested_path
        
        # 2. Try extension fallback (only if path is inside slide_dir or relative)
        # Get the base filename without extension
        basename = os.path.basename(requested_path)
        name_no_ext = os.path.splitext(basename)[0]
        
        supported_exts = ['.png', '.jpg', '.jpeg', '.bmp', '.webp']
        
        print(f"[Composer] Warning: '{basename}' not found. Searching for alternatives...")
        
        for ext in supported_exts:
            candidate_name = name_no_ext + ext
            candidate_path = os.path.join(slide_dir, candidate_name)
            if os.path.exists(candidate_path):
                print(f"[Composer] Found alternative: {candidate_name}")
                return candidate_path
                
        return None

    def render_video(self, script_path, audio_path, srt_path, output_path):
        """
        Composes the final video from the script, audio, and subtitles.
        """
        print(f"\n[Composer] Reading script: {script_path}")
        with open(script_path, 'r', encoding='utf-8') as f:
            script = json.load(f)

        # Determine slide directory (assuming sibling 'slides' folder to script)
        # Structure: input/script.json -> input/slides/image.png
        base_input_dir = os.path.dirname(script_path)
        slide_dir = os.path.join(base_input_dir, "slides")
        
        video_streams = []
        
        # 1. Generate Video Streams for each slide
        for item in script:
            filename = item['slide']
            
            # Construct full path attempt
            if os.path.isabs(filename):
                target_path = filename
                # If absolute path provided, slide_dir context might be ambiguous, 
                # but we use the file's dir for fallback search if needed.
                search_dir = os.path.dirname(filename)
            else:
                target_path = os.path.join(slide_dir, filename)
                search_dir = slide_dir
            
            # Resolve actual file path with fallback logic
            full_path = self._find_image_file(target_path, search_dir)
            
            if not full_path:
                print(f"[Composer] Error: Slide not found: {target_path}")
                raise FileNotFoundError(f"Slide image not found: {filename} (checked extensions: png, jpg, jpeg, bmp, webp)")

            duration = item.get('duration', self.config['effects']['default_slide_duration'])
            effect = item.get('effect', 'static')
            
            print(f"[Composer] processing slide: {os.path.basename(full_path)} | duration: {duration}s | effect: {effect}")
            
            # Generate stream node
            stream = self.vfx.generate_slide_stream(full_path, duration, effect)
            video_streams.append(stream)

        if not video_streams:
            raise ValueError("No slides processed from script.")

        # 2. Concatenate all slide streams
        # .concat(*streams) joins them sequentially
        print("[Composer] Concatenating video segments...")
        joined_video = ffmpeg.concat(*video_streams)

        # 3. Burn Subtitles (if enabled and file exists)
        if self.config['subtitles']['enable'] and srt_path and os.path.exists(srt_path):
            print(f"[Composer] Burning subtitles from {srt_path}...")
            # FFmpeg requires forward slashes or escaped backslashes for paths in filters
            # and often prefers absolute paths.
            abs_srt_path = os.path.abspath(srt_path).replace('\\', '/')
            style = self.config['subtitles']['style']
            
            # Apply subtitles filter to the video stream
            joined_video = joined_video.filter('subtitles', abs_srt_path, force_style=style)

        # 4. Add Audio
        print(f"[Composer] Mixing audio from {audio_path}...")
        input_audio = ffmpeg.input(audio_path)

        # 5. Output Configuration
        print(f"[Composer] Rendering final video to {output_path}...")
        
        output_args = {
            'vcodec': 'libx264',
            'acodec': 'aac',
            'pix_fmt': 'yuv420p',  # Essential for broad compatibility
            'r': self.fps,
            'preset': self.config['video']['preset'],
            'video_bitrate': self.config['video']['video_bitrate'],
            'audio_bitrate': self.config['audio']['audio_bitrate'],
        }

        # Combine video and audio into output
        pipeline = ffmpeg.output(
            joined_video,
            input_audio,
            output_path,
            **output_args
        )

        # 6. Run Execution
        # overwrite_output=True adds -y
        pipeline.run(overwrite_output=True)
        print(f"[Composer] Success! Video saved to {output_path}")
