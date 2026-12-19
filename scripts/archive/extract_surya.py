import json

with open("data/raw/surya_output_padded/sample_line_padded/results.json", encoding="utf-8") as f:
    data = json.load(f)

html = data["sample_line_padded"][0]["blocks"][0]["html"]
text = html.replace("<br/>", "\n").replace("<p>", "").replace("</p>", "").strip()

with open("data/raw/surya_output.txt", "w", encoding="utf-8") as f:
    f.write(text)

print(text)