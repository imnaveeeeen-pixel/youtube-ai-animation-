import re

TERMS = {"GPT": "G P T", "LLM": "L L M", "LLMs": "L L Ms", "AI": "A I", "GPU": "G P U", "GPUs": "G P Us", "NVIDIA": "en vidia", "Nvidia": "en vidia", "OpenAI": "Open A I", "API": "A P I", "CEO": "C E O",
         "CTO": "C T O", "AGI": "A G I", "vs": "versus", "%": " percent", "Anthropic": "An-throp-ik", "Amodei": "Ah-mo-day", "Dario": "Dah-ree-oh", "Gemini": "Jem-in-eye", "xAI": "ex A I",
         "DeepMind": "Deep Mind", "Meta": "Meta", "Mistral": "Miss-trahl", "Qwen": "Chwen", "DeepSeek": "Deep Seek", "TPU": "T P U", "UK": "U K", "US": "U S", "EU": "E U", "SaaS": "sass",
         "RBI": "R B I", "SEBI": "Sebi", "SIP": "S I P", "SIPs": "S I Ps", "UPI": "U P I", "EMI": "E M I", "EMIs": "E M Is", "FD": "F D", "FDs": "F Ds", "GST": "G S T", "NSE": "N S E", "BSE": "B S E",
         "PPF": "P P F", "EPF": "E P F", "NPS": "N P S", "ETF": "E T F", "ETFs": "E T Fs", "IPO": "I P O", "GDP": "G D P", "NAV": "N A V", "KYC": "K Y C", "ITR": "I T R", "RBI's": "R B I's",
         "FII": "F I I", "FIIs": "F I Is", "DII": "D I I", "CAGR": "C A G R", "LIC": "L I C", "HDFC": "H D F C", "ICICI": "I C I C I", "SBI": "S B I", "TDS": "T D S", "NEFT": "N E F T",
         "RTGS": "R T G S", "IMPS": "I M P S", "MSME": "M S M E", "CPI": "C P I", "MPC": "M P C", "EV": "E V", "Zerodha": "Zeh-ro-dha", "Sensex": "Sen-sex", "Rs.": "rupees", "Rs": "rupees",
         "NIFTY": "Nifty", "AMFI": "Am-fee", "CIBIL": "Sibil", "NPCI": "N P C I", "DICGC": "D I C G C", "ELSS": "E L S S"}

TERMS.update({
    # AI products, models and companies
    "ChatGPT": "Chat G P T", "Claude": "Clawd", "Llama": "Lah-muh", "Grok": "Grock", "Sora": "Soar-uh", "Veo": "Vay-oh", "Gemma": "Jem-uh", "Midjourney": "Mid-journey", "Copilot": "Co-pilot",
    "Perplexity": "Per-plex-ity", "Hugging": "Hugging", "PyTorch": "Pie-torch", "TensorFlow": "Tensor-flow", "CUDA": "Koo-duh", "Blackwell": "Black-well", "Hopper": "Hopper",
    "TSMC": "T S M C", "AMD": "A M D", "ASML": "A S M L", "ARM": "Arm", "IBM": "I B M", "AWS": "A W S", "GCP": "G C P", "SAP": "S A P", "OpenAI's": "Open A I's", "Nvidia's": "en vidia's",
    "Gemini's": "Jem-in-eye's", "Anthropic's": "An-throp-ik's", "DeepSeek's": "Deep Seek's", "Moonshot": "Moon-shot", "Kimi": "Kee-mee", "Manus": "Mah-nus", "Cursor": "Cur-sir",
    "Groq": "Grock", "Cerebras": "Seh-ree-bras", "Palantir": "Pal-an-teer", "Mythos": "Mith-os", "Fable": "Fay-bul", "Haiku": "High-koo", "Sonnet": "Sonnet", "Opus": "Oh-pus",
    # people
    "Altman": "Alt-man", "Sutskever": "Soot-skever", "Hassabis": "Ha-sah-bis", "Karpathy": "Kar-pah-thee", "Suleyman": "Soo-lay-man", "Zuckerberg": "Zuck-er-berg", "Huang": "Hwong",
    "Nadella": "Nah-del-uh", "Pichai": "Pih-chai", "Musk": "Musk", "Hinton": "Hinton", "Bengio": "Ben-jee-oh", "LeCun": "Leh-Kun", "Murati": "Moo-rah-tee", "Wang": "Wahng",
    # technical terms
    "AGI": "A G I", "ASI": "A S I", "RLHF": "R L H F", "NLP": "N L P", "GenAI": "Gen A I", "SOTA": "so-tah", "OSS": "O S S", "H100": "H one hundred", "H200": "H two hundred", "B200": "B two hundred",
    "GB200": "G B two hundred", "HBM": "H B M", "NPU": "N P U", "CPU": "C P U", "SSD": "S S D", "iOS": "i O S", "macOS": "mac O S", "UI": "U I", "UX": "U X", "AR": "A R", "VR": "V R", "IoT": "I o T",
    "5G": "five G", "Wi-Fi": "Why-fy", "URL": "U R L", "FPS": "F P S", "SDK": "S D K", "RAG": "rag", "LoRA": "Lora", "MoE": "M o E", "ARR": "A R R", "VC": "V C", "VCs": "V Cs", "IP": "I P",
    "multimodal": "multi-modal", "inference": "inference", "agentic": "a-jen-tick", "deepfake": "deep-fake", "deepfakes": "deep-fakes", "jailbreak": "jail-break", "chatbots": "chat-bots", "chatbot": "chat-bot",
    "GitHub": "Git-hub", "Hacker": "Hacker", "OS": "O S", "PC": "P C", "PCs": "P Cs", "TV": "T V", "EV": "E V", "EVs": "E Vs", "AI-powered": "A I powered", "AI-generated": "A I generated",
    # government and regulators
    "FTC": "F T C", "DOJ": "D O J", "SEC": "S E C", "FDA": "F D A", "FAA": "F A A", "FBI": "F B I", "CIA": "C I A", "NSA": "N S A", "NIST": "Nist", "DARPA": "Dar-pa", "NATO": "Nay-toe", "GDPR": "G D P R",
    "DMCA": "D M C A", "OECD": "O E C D", "UN": "U N", "IMF": "I M F", "DHS": "D H S", "FCC": "F C C", "CFPB": "C F P B", "EEOC": "E E O C", "TSA": "T S A", "PAC": "pack",
})


def prepare(text):
    text = re.sub(r"\s+", " ", text.replace("’", "'").replace("“", '"').replace("”", '"')).strip()
    text = re.sub(r"\$(\d[\d,.]*)\s*(billion|million|trillion)", r"\1 \2 dollars", text)
    text = re.sub(r"₹\s?(\d[\d,.]*)(?:\s+(lakh crore|crore|lakh|thousand|billion|million|trillion))?", lambda m: m.group(1) + (" " + m.group(2) if m.group(2) else "") + " rupees", text)
    for k, v in TERMS.items():
        text = re.sub(rf"(?<![A-Za-z]){re.escape(k)}(?![A-Za-z])" if k.isalpha() else re.escape(k), v, text)
    return text
