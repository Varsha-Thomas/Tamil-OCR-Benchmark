"""
sabaridsnfuji/Tamil_Offline_Handwritten_OCR, wired up as a benchmark_cli.py
--model-file — https://huggingface.co/sabaridsnfuji/Tamil_Offline_Handwritten_OCR

Why this one: unlike the Sarvam attempt, this runs entirely on your own
machine. No API key, no beta waitlist, no rate limits. It's a small
(0.2B-parameter) vision-encoder/text-decoder model purpose-built for Tamil
handwriting (their own reported numbers: ~79% character accuracy, CER
~0.073 on their validation set) — so it should do best on this project's
handwritten-text datasets (hw_words_tamil_sample, self_collected_handwritten)
and likely worse on the printed/scene-text/synthetic ones, since that's not
what it was trained for.

Setup (one-time):
    pip install torch transformers pillow
    (torch is the big download here — a few hundred MB to a couple GB
    depending on what's already on your machine; CPU-only is fine, just
    slower per image than a GPU would be)

    The first time you run this, it'll also download the model weights
    themselves from Hugging Face (a few hundred MB) — that happens
    automatically, no separate step needed, but it does need an internet
    connection for that first run. After that they're cached locally.

Run:
    python benchmark_cli.py --model-file sample_model_tamil_hw_ocr.py --base-url http://localhost:3000
"""

from PIL import Image
from transformers import AutoImageProcessor, AutoTokenizer, TrOCRProcessor, VisionEncoderDecoderModel

MODEL_REPO = "sabaridsnfuji/Tamil_Offline_Handwritten_OCR"

# Loaded once at import time, per the project's own convention (see
# sample_model.py) — reloading per image would be far slower.
#
# Note: the model card's own example uses AutoFeatureExtractor, but recent
# transformers versions moved image preprocessing to AutoImageProcessor and
# narrowed AutoFeatureExtractor to audio models only — AutoImageProcessor is
# the current equivalent for a vision model like this one.
print("Loading Tamil handwritten OCR model (first run downloads it, can take a minute)...")
_image_processor = AutoImageProcessor.from_pretrained("google/vit-base-patch16-224-in21k")
_tokenizer = AutoTokenizer.from_pretrained("d42kw01f/Tamil-RoBERTa")
try:
    _processor = TrOCRProcessor(image_processor=_image_processor, tokenizer=_tokenizer)
except TypeError:
    # older transformers versions still expect this constructor's old kwarg name
    _processor = TrOCRProcessor(feature_extractor=_image_processor, tokenizer=_tokenizer)
_model = VisionEncoderDecoderModel.from_pretrained(MODEL_REPO)
print("Model loaded.")


def recognize(image_path: str) -> str:
    image = Image.open(image_path).convert("RGB")
    pixel_values = _processor(image, return_tensors="pt").pixel_values
    generated_ids = _model.generate(pixel_values)
    return _processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
