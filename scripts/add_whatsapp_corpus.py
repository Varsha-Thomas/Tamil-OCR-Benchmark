import zipfile, shutil
from pathlib import Path

ZIP_PATH = Path(r"E:\WhatsApp Unknown 2026-09-20 at 10.11.54.zip")
EXTRACT_DIR = Path("data/raw/_wa_extract_temp")
SC_DEST = Path("data/raw/self_collected_handwritten/images")
INDIC_DEST = Path("data/raw/indicstr12_sample/images")
GT_PATH = Path("data/raw/self_collected_handwritten/ground_truth.tsv")

EXTRACT_DIR.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(ZIP_PATH) as z:
    z.extractall(EXTRACT_DIR)

images = sorted(EXTRACT_DIR.glob("*.jpeg"))
if len(images) != 20:
    raise SystemExit(f"Expected 20 images, found {len(images)}: {[p.name for p in images]}")

texts = [
    "வட மாநில கட்சிகள் அனைத்தும் திமுகவுக்கு நோ,",
    "கடந்த லோக்சபா தேர்தலில் உதயநிதி பேச்சால் கடுப்பு",
    "தமிழகத்தில் நவோதயா பள்ளிகளை கொண்டு வர வேண்டும்",
    "தவெக அரசுக்கு மத்திய அமைச்சர் எல். முருகன் வலியுறுத்தல்",
    "சாப்ட்வேர் சேவை ஏற்றுமதி ரூ.21 லட்சம் கோடியை எட்டியது;",
    "கிரீனலாந்தில் ராணுவ தளம் ஒப்பந்தம் செய்தது அமெரிக்கா",
    "ராகுல், பிரியங்கா விநாயகர் சதுர்த்தி விழாவில் ஏன்",
    "உங்ககுள்க்கு எப்படி இருக்கிறது",
    "என் பெயர் ரகு",
    "உங்களுக்கு என் உதவி வேண்டுமா?",
    "எனக்கு வழி தெரியவில்லை",
    "இதன் விலை என்ன?",
    "தயவசெய்து இங்கே வாருங்கள்",
    "நான் நன்றாக இருக்கிறேன்",
    "உங்களுக்கு சந்திப்பதில் மகிழ்ச்சி",
    "இன்று நல்ல நாள்",
    "நீங்கள் அங்கே போகிறீர்கள்?",
    "எனக்கு தண்ணீர் வேண்டும்",
    "நான் புரிந்து கொண்டேன்",
    "உங்களிடம் பேசி மகிழ்ந்தேன்",
]

assert len(texts) == 20

SC_DEST.mkdir(parents=True, exist_ok=True)
INDIC_DEST.mkdir(parents=True, exist_ok=True)

rows = []
for i, (img_path, text) in enumerate(zip(images, texts)):
    new_name = f"{26 + i}.jpg"
    shutil.copy(img_path, SC_DEST / new_name)
    shutil.copy(img_path, INDIC_DEST / f"sc_{new_name}")
    rows.append((new_name, text))

with open(GT_PATH, "a", encoding="utf-8", newline="\n") as f:
    for fname, text in rows:
        f.write(f"{fname}\t{text}\n")

shutil.rmtree(EXTRACT_DIR)

print(f"Added {len(rows)} images: {rows[0][0]} .. {rows[-1][0]}")
print(f"Appended {len(rows)} rows to {GT_PATH}")
