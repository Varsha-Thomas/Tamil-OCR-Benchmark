import sys, re, regex

def normalize(text):
    text = text.replace("\ufeff", "").replace("\u200c", "").replace("\u200d", "")
    return re.sub(r"\s+", " ", text.strip())

def grapheme_clusters(text):
    return regex.findall(r"\X", normalize(text))

def edit_distance(ref, hyp):
    n, m = len(ref), len(hyp)
    dp = [[0]*(m+1) for _ in range(n+1)]
    for i in range(n+1):
        dp[i][0] = i
    for j in range(m+1):
        dp[0][j] = j
    for i in range(1, n+1):
        for j in range(1, m+1):
            if ref[i-1] == hyp[j-1]:
                dp[i][j] = dp[i-1][j-1]
            else:
                dp[i][j] = 1 + min(dp[i-1][j], dp[i][j-1], dp[i-1][j-1])
    return dp[n][m]

def cer(ref_text, hyp_text):
    ref = grapheme_clusters(ref_text)
    hyp = grapheme_clusters(hyp_text)
    dist = edit_distance(ref, hyp)
    return dist / len(ref), ref, hyp

hyp_path = sys.argv[1] if len(sys.argv) > 1 else "data/raw/tesseract_output.txt"

with open("data/raw/reference.txt", encoding="utf-8-sig") as f:
    ref_text = f.read()
with open(hyp_path, encoding="utf-8-sig") as f:
    hyp_text = f.read()

score, ref_clusters, hyp_clusters = cer(ref_text, hyp_text)
print("Reference (" + str(len(ref_clusters)) + " graphemes):", ref_clusters)
print(hyp_path + " (" + str(len(hyp_clusters)) + " graphemes):", hyp_clusters)
print("Grapheme-aware CER: {:.1%}".format(score))