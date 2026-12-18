import sys
sys.path.insert(0, "scripts")
from ocr_output_classifier import load_ground_truth, DATASETS

gt = load_ground_truth("indicstr12_sample")
stems = [
    "59_20_109_332_211_331_210_390_109_393",
    "122_3_653_76_703_75_703_147_654_147",
    "48_0_29_3_221_5_221_136_30_135",
    "334_9_101_386_206_384_204_418_96_418",
    "238_3_131_262_230_276_228_352_130_342",
    "129_1_15_351_47_350_47_361_15_362",
    "311_0_352_309_400_309_400_326_352_326",
    "237_16_317_208_429_206_434_251_318_252",
]
for s in stems:
    print(f"{s}: ref={gt.get(s, 'NOT FOUND')!r}")
