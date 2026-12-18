from paddleocr import PaddleOCRVL

pipeline = PaddleOCRVL()
output = pipeline.predict("data/raw/sample_line_padded.png")

for res in output:
    res.save_to_markdown(save_path="data/raw/paddleocr_output")
    print(res)