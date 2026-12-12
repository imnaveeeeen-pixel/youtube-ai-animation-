import re

TERMS = {"GPT": "G P T", "LLM": "L L M", "AI": "A I", "GPU": "G P U", "NVIDIA": "en vidia", "OpenAI": "Open A I", "API": "A P I", "CEO": "C E O", "vs": "versus", "%": " percent"}


def prepare(text):
    text = re.sub(r"\s+", " ", text.replace("’", "'").replace("“", '"').replace("”", '"')).strip()
    text = re.sub(r"\$(\d[\d,.]*)\s*(billion|million|trillion)", r"\1 \2 dollars", text)
    for k, v in TERMS.items():
        text = re.sub(rf"(?<![A-Za-z]){re.escape(k)}(?![A-Za-z])" if k.isalpha() else re.escape(k), v, text)
    return text
