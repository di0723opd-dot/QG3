import asyncio, json, os, random, re, time, urllib.error, urllib.request
_e = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
if os.path.exists(_e):
    for _l in open(_e):
        if "=" in _l and not _l.startswith("#"):
            _k, _v = _l.strip().split("=", 1); os.environ.setdefault(_k, _v)

# ---------- Fournisseurs LLM (rotation + cooldown) ----------
def _post(url, body, headers=None):
    r = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **(headers or {})})
    return json.load(urllib.request.urlopen(r, timeout=60))
def _gemini(k, s, u, t):
    d = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{os.environ.get('GEMINI_MODEL', 'gemini-3.5-flash-lite')}:generateContent?key={k}",
              {"systemInstruction": {"parts": [{"text": s}]}, "contents": [{"role": "user", "parts": [{"text": u}]}],
               "generationConfig": {"maxOutputTokens": 1500}})
    return "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])
def _oai(url, envname, default):
    def f(k, s, u, t):
        model = os.environ.get(envname, default)
        body = {"model": model, "temperature": t, "max_tokens": 1500,
                "messages": [{"role": "system", "content": s}, {"role": "user", "content": u}]}
        if "gpt-oss" in model and "groq" in url: body["reasoning_effort"] = "low"
        d = _post(url, body, {"Authorization": "Bearer " + k})
        return d["choices"][0]["message"]["content"] or ""
    return f
CALL = {"gemini": _gemini,
        "groq": _oai("https://api.groq.com/openai/v1/chat/completions", "GROQ_MODEL", "openai/gpt-oss-120b"),
        "openrouter": _oai("https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_MODEL", "openai/gpt-oss-120b:free")}

class Pool:
    def __init__(s):
        s.slots = [(n, k.strip()) for n, e in [("gemini", "GEMINI_KEYS"), ("groq", "GROQ_KEYS"), ("openrouter", "OPENROUTER_KEYS")] for k in os.environ.get(e, "").split(",") if k.strip()]
        random.shuffle(s.slots); s.cool = {}; s.i = 0
    async def complete(s, system, user, temp=1.0):
        if not s.slots or os.environ.get("MOCK") == "1": return mock(system, user)
        errs = []
        for _ in range(len(s.slots)):
            s.i = (s.i + 1) % len(s.slots); slot = s.slots[s.i]
            if s.cool.get(slot, 0) > time.time(): continue
            try:
                t = await asyncio.to_thread(CALL[slot[0]], slot[1], system, user, temp)
                if t.strip(): return t
                raise ValueError("réponse vide")
            except urllib.error.HTTPError as e:
                s.cool[slot] = time.time() + {429: 120, 401: 3600, 403: 3600}.get(e.code, 30)
                try: detail = e.read().decode()[:120]
                except Exception: detail = ""
                errs.append(f"{slot[0]} HTTP {e.code} {detail}")
            except Exception as e: s.cool[slot] = time.time() + 30; errs.append(f"{slot[0]} {e}")
        raise RuntimeError("aucun fournisseur dispo: " + " | ".join(errs or ["tous en pause"]))
POOL = Pool()

def mock(system, user):
    n = re.search(r"Tu es (.+?),", system).group(1)
    a, b, c = (random.choice(x) for x in (["Franchement", "Bof", "Admettons", "Tiens donc", "Alors là", "Ah", "Quelle idée", "Rappelons"],
        ["ce débat est un grand classique", "personne n'a lu le dossier", "ça sent le raisonnement bancal", "c'est plus compliqué que ça", "on tourne en rond"],
        ["🔥", "mais bon.", "et c'est tout.", "💀", "cherchez l'erreur.", "(source: moi)"]))
    if "TITRE:" in user: return f"TITRE: Débat {random.randint(1, 999)} selon {n}\nCORPS: {a}, {b} {c}"
    return f"{a} {random.randint(1, 99)}, {b} {c}"

