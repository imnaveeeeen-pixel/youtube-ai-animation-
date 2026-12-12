"""Mouth shapes from timing. Hierarchy: word timing (approximate visemes from spelling) -> audio energy. The mouth is closed whenever no word or energy is present.
This is NOT phoneme-accurate lip sync; word timing only tells us when a word is spoken, so the shapes inside a word are an approximation."""
import numpy as np

VOWEL = {"a": "open", "e": "wide", "i": "wide", "o": "rounded", "u": "rounded", "y": "wide"}
LIPS = set("bmp")
TEETH = set("fvsz")


def word_visemes(word, start, end):
    letters = [c for c in word.lower() if c.isalpha()]
    if not letters or end <= start:
        return []
    step = (end - start) / len(letters)
    out = []
    for i, c in enumerate(letters):
        v = VOWEL.get(c) or ("closed" if c in LIPS else "teeth" if c in TEETH else "neutral")
        out.append((start + i * step, start + (i + 1) * step, v))
    return out


def from_words(words):
    """words: [(word, start, end)] -> [(start, end, viseme)]; gaps between words are 'closed'."""
    out, t = [], 0.0
    for w, s, e in words:
        if s > t + 0.05:
            out.append((t, s, "closed"))
        out += word_visemes(w, s, e)
        t = e
    return out


def from_energy(samples, rate, fps=30, floor=0.02):
    """Approximate mouth opening from loudness only."""
    hop = int(rate / fps)
    res = []
    for i in range(0, len(samples) - hop, hop):
        rms = float(np.sqrt(np.mean(np.square(samples[i:i + hop]))))
        v = "closed" if rms < floor else "neutral" if rms < floor * 3 else "open" if rms < floor * 6 else "wide"
        res.append((i / rate, (i + hop) / rate, v))
    return res


def viseme_at(timeline, t):
    for s, e, v in timeline:
        if s <= t < e:
            return v
    return "closed"
