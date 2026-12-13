import re

TERMS = {"GPT": "G P T", "LLM": "L L M", "LLMs": "L L Ms", "AI": "A I", "GPU": "G P U", "GPUs": "G P Us", "NVIDIA": "en vidia", "Nvidia": "en vidia", "OpenAI": "Open A I", "API": "A P I", "CEO": "C E O",
         "CTO": "C T O", "AGI": "A G I", "vs": "versus", "%": " percent", "Anthropic": "An-throp-ik", "Amodei": "Ah-mo-day", "Dario": "Dah-ree-oh", "Gemini": "Jem-in-eye", "xAI": "ex A I",
         "DeepMind": "Deep Mind", "Meta": "Meta", "Mistral": "Miss-trahl", "Qwen": "Chwen", "DeepSeek": "Deep Seek", "TPU": "T P U", "UK": "U K", "US": "U S", "EU": "E U", "SaaS": "sass"}


def prepare(text):
    text = re.sub(r"\s+", " ", text.replace("’", "'").replace("“", '"').replace("”", '"')).strip()
    text = re.sub(r"\$(\d[\d,.]*)\s*(billion|million|trillion)", r"\1 \2 dollars", text)
    for k, v in TERMS.items():
        text = re.sub(rf"(?<![A-Za-z]){re.escape(k)}(?![A-Za-z])" if k.isalpha() else re.escape(k), v, text)
    return text
