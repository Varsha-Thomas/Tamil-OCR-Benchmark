"""
Fill-in-the-blank template for benchmark_cli.py --model-file.

Load your model ONCE at module level (so it's not reloaded per image), then
implement recognize() to return the predicted Tamil text for one image.
"""

# ---- 1. Load your model once, at import time ----
# Example (replace with your actual model loading code):
#
# import torch
# model = torch.load("my_model.pt")
# model.eval()


def recognize(image_path: str) -> str:
    """Return the predicted Tamil text for the image at image_path."""
    # ---- 2. Run inference ----
    # Example:
    #
    # from PIL import Image
    # img = Image.open(image_path)
    # with torch.no_grad():
    #     prediction = model(img)
    # return prediction

    raise NotImplementedError("Fill in recognize() with your model's inference call.")
