# Requires: pip install imageio[ffmpeg]
# The imageio[ffmpeg] package includes the ffmpeg codec for MP4 video encoding.

import numpy as np
from PIL import Image
import imageio

from config import FPS


class VideoWriter:
    def __init__(self, output_path: str):
        """
        Store the output path. Do not open the writer yet.
        """
        self.output_path = output_path
        self.writer = None

    def __enter__(self) -> "VideoWriter":
        """
        Open imageio.get_writer with:
          - output_path
          - fps=FPS
          - codec="libx264"
          - pixelfmt="yuv420p"
          - quality=8
        Store it as self.writer.
        Return self.
        """
        self.writer = imageio.get_writer(
            self.output_path,
            fps=FPS,
            codec="libx264",
            pixelformat="yuv420p",
            quality=8,
            macro_block_size=1,
        )
        return self

    def write_frame(self, image: Image.Image) -> None:
        """
        Convert the PIL Image to a numpy array (np.array(image)) and write it.
        """
        self.writer.append_data(np.array(image))

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """
        Close self.writer. Do not swallow exceptions.
        """
        self.writer.close()
