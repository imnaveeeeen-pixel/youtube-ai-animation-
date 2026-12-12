def _ts(t, sep):
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d}{sep}{int(round((s - int(s)) * 1000)):03d}"


def chunks(words, max_words=5, max_gap=0.8):
    cur = []
    for w in words:
        if cur and (len(cur) >= max_words or w["start"] - cur[-1]["end"] > max_gap):
            yield cur
            cur = []
        cur.append(w)
    if cur:
        yield cur


def srt(words, **kw):
    return "\n".join(f"{i}\n{_ts(c[0]['start'], ',')} --> {_ts(c[-1]['end'], ',')}\n{' '.join(w['word'] for w in c)}\n" for i, c in enumerate(chunks(words, **kw), 1))


def vtt(words, **kw):
    return "WEBVTT\n\n" + "\n".join(f"{_ts(c[0]['start'], '.')} --> {_ts(c[-1]['end'], '.')}\n{' '.join(w['word'] for w in c)}\n" for c in chunks(words, **kw))
