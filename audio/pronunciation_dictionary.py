import re

TERMS = {"GPT": "G P T", "LLM": "L L M", "LLMs": "L L Ms", "AI": "A I", "GPU": "G P U", "GPUs": "G P Us", "NVIDIA": "en vidia", "Nvidia": "en vidia", "OpenAI": "Open A I", "API": "A P I", "CEO": "C E O",
         "CTO": "C T O", "AGI": "A G I", "vs": "versus", "%": " percent", "Anthropic": "An-throp-ik", "Amodei": "Ah-mo-day", "Dario": "Dah-ree-oh", "Gemini": "Jem-in-eye", "xAI": "ex A I",
         "DeepMind": "Deep Mind", "Meta": "Meta", "Mistral": "Miss-trahl", "Qwen": "Chwen", "DeepSeek": "Deep Seek", "TPU": "T P U", "UK": "U K", "US": "U S", "EU": "E U", "SaaS": "sass",
         "RBI": "R B I", "SEBI": "Sebi", "SIP": "S I P", "SIPs": "S I Ps", "UPI": "U P I", "EMI": "E M I", "EMIs": "E M Is", "FD": "F D", "FDs": "F Ds", "GST": "G S T", "NSE": "N S E", "BSE": "B S E",
         "PPF": "P P F", "EPF": "E P F", "NPS": "N P S", "ETF": "E T F", "ETFs": "E T Fs", "IPO": "I P O", "GDP": "G D P", "NAV": "N A V", "KYC": "K Y C", "ITR": "I T R", "RBI's": "R B I's"}


def prepare(text):
    text = re.sub(r"\s+", " ", text.replace("’", "'").replace("“", '"').replace("”", '"')).strip()
    text = re.sub(r"\$(\d[\d,.]*)\s*(billion|million|trillion)", r"\1 \2 dollars", text)
    text = re.sub(r"₹\s?(\d[\d,.]*)(?:\s+(lakh crore|crore|lakh|thousand|billion|million|trillion))?", lambda m: m.group(1) + (" " + m.group(2) if m.group(2) else "") + " rupees", text)
    for k, v in TERMS.items():
        text = re.sub(rf"(?<![A-Za-z]){re.escape(k)}(?![A-Za-z])" if k.isalpha() else re.escape(k), v, text)
    return text
