import os, requests
k=os.getenv("PEXELS_API_KEY"); x=os.getenv("PIXABAY_API_KEY") or k
print("keys set:", bool(k), bool(x), len(k or ""), len(x or ""))
r=requests.get("https://api.pexels.com/v1/search",headers={"Authorization":k or ""},params={"query":"courtroom gavel","orientation":"portrait","per_page":3},timeout=30)
print("PEXELS", r.status_code, r.text[:200], dict(list(r.headers.items())[:0]))
r=requests.get("https://pixabay.com/api/",params={"key":x,"q":"courtroom gavel","image_type":"photo","per_page":3,"orientation":"vertical"},timeout=30)
print("PIXABAY", r.status_code, r.text[:200])
