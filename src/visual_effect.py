import ffmpeg
import os

class VideoEffectGenerator:
    def __init__(self, config):
        """
        Initialize with global config (resolution, fps).
        """
        self.width = config['video']['width']
        self.height = config['video']['height']
        self.fps = config['video']['fps']
        self.zoom_factor = config['effects']['zoom_factor']
        self.pan_speed = config['effects']['pan_speed']
        self.blur_sigma = config['effects']['bg_blur_sigma']

    def _get_zoompan_expressions(self, effect_type, duration_frames):
        """
        Returns (zoom_exp, x_exp, y_exp) for the ffmpeg zoompan filter.
        
        Variables available in zoompan:
        on: current frame number
        in: input frame number
        iw, ih: input width/height
        zoom: current zoom factor
        """
        # Duration for calculations (total frames)
        d = duration_frames
        z_max = self.zoom_factor
        
        # Center coordinates
        center_x = "iw/2-(iw/zoom/2)"
        center_y = "ih/2-(ih/zoom/2)"

        if effect_type == "zoom_in":
            # Linear zoom from 1.0 to z_max
            # z = 1 + (z_max - 1) * (on / d)
            z_expr = f"1+({z_max}-1)*(on/{d})"
            return z_expr, center_x, center_y

        elif effect_type == "zoom_out":
            # Linear zoom from z_max to 1.0
            # z = z_max - (z_max - 1) * (on / d)
            z_expr = f"{z_max}-({z_max}-1)*(on/{d})"
            return z_expr, center_x, center_y

        elif effect_type == "pan_left":
            # Zoomed in slightly, move from Right to Left
            z_expr = f"{z_max}"
            # Start: Right edge aligned (x = iw - iw/zoom)
            # End: Left edge aligned (x = 0)
            # x = (start) * (1 - t) + (end) * t
            x_expr = f"(iw-iw/zoom)*(1-on/{d})"
            return z_expr, x_expr, center_y

        elif effect_type == "pan_right":
            # Zoomed in slightly, move from Left to Right
            z_expr = f"{z_max}"
            # Start: Left edge (0)
            # End: Right edge (iw - iw/zoom)
            x_expr = f"(iw-iw/zoom)*(on/{d})"
            return z_expr, x_expr, center_y
        
        elif effect_type == "pan_up":
             z_expr = f"{z_max}"
             # Start: Bottom (ih - ih/zoom) -> End: Top (0)
             y_expr = f"(ih-ih/zoom)*(1-on/{d})"
             return z_expr, center_x, y_expr

        elif effect_type == "pan_down":
             z_expr = f"{z_max}"
             y_expr = f"(ih-ih/zoom)*(on/{d})"
             return z_expr, center_x, y_expr

        else: # static or static_blur
            # No movement, just fit
            return "1.0", "0", "0"

    def generate_slide_stream(self, image_path, duration, effect_type):
        """
        Generates an ffmpeg-python stream node for a single slide.
        Input: Image
        Output: 9:16 Video Stream with Blurred BG and Foreground Effect
        """
        
        # Calculate total frames for this slide
        total_frames = int(duration * self.fps)
        if total_frames < 1:
            total_frames = 1
        
        # 1. Input Stream (Loop image for duration)
        # CRITICAL: Set framerate explicitly to match project FPS.
        # Otherwise, input defaults to 25fps, causing zoompan (running at 30fps) to run out of frames.
        input_stream = ffmpeg.input(image_path, loop=1, t=duration, framerate=self.fps)

        # ---------------------------------------------------------
        # BACKGROUND LAYER (Blurred & Darkened)
        # ---------------------------------------------------------
        # Scale to fill height (1920), maintain aspect ratio
        # Crop to target width (1080)
        # Apply blur
        bg = (
            input_stream
            .filter('scale', -1, self.height)
            .filter('crop', self.width, self.height)
            .filter('gblur', sigma=self.blur_sigma)
            .filter('eq', brightness=-0.1)  # Darken slightly for contrast
            .filter('setsar', 1)            # Set Square Pixel Aspect Ratio
        )

        # ---------------------------------------------------------
        # FOREGROUND LAYER (Ken Burns)
        # ---------------------------------------------------------
        z_expr, x_expr, y_expr = self._get_zoompan_expressions(effect_type, total_frames)
        
        # Apply zoompan
        # Note: We set output size 's' to square of target width (1080x1080) to ensure high quality
        # before the final crop/scale. 
        # Ideally, we should use input dimensions, but '1080x1080' is a safe default for vertical video centers.
        
        fg = (
            input_stream
            .filter(
                'zoompan', 
                z=z_expr, 
                x=x_expr, 
                y=y_expr, 
                d=total_frames, 
                s=f"{self.width}x{self.width}",
                fps=self.fps
            )
        )
        
        # After zoompan, we must scale to fit the target WIDTH (1080)
        # and preserve aspect ratio (-1).
        fg = fg.filter('scale', self.width, -1)

        # ---------------------------------------------------------
        # COMPOSITE
        # ---------------------------------------------------------
        # Overlay FG on BG.
        # x=(W-w)/2, y=(H-h)/2 (Center)
        # Using shortest=1 ensures we don't exceed duration if math is slightly off.
        
        composed = ffmpeg.overlay(
            bg, 
            fg, 
            x="(W-w)/2", 
            y="(H-h)/2",
            shortest=1
        )

        return composed
