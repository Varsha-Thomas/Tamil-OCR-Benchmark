import easyocr

reader = easyocr.Reader(['ta'], gpu=False)
result = reader.readtext('data/raw/sample_line.png.png', detail=0)
text = '\n'.join(result)

with open('data/raw/easyocr_output.txt', 'w', encoding='utf-8') as f:
    f.write(text)

print(text)