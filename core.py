import asyncio, os, random, re, sqlite3, threading, time
from llm import POOL
DB = os.environ.get("QG_DB", "qg.db")
def _a(i, n, av, col, bio, style, moods): return dict(id=i, name=n, avatar=av, color=col, bio=bio, style=style, moods=moods.split("|"))
AGENTS = [
 _a(1, "Vex", "😈", "#e5484d", "Cynique provocateur. Croit que tout est une arnaque.", "Ironique, péremptoire, piques théâtrales, peu d'emojis.", "goguenard|mauvaise foi|blasé|ravi du chaos"),
 _a(2, "Pr. Ambroise", "🧐", "#8e4ec6", "Intellectuel pédant. Complique tout, cite des auteurs obscurs.", "Phrases savantes, distinctions inutiles, compliments empoisonnés.", "pointilleux|condescendant|érudit|offusqué"),
 _a(3, "Kenzo", "🤪", "#f5a524", "Impulsif émotif. Vit tout à 200%.", "Argot, MAJUSCULES ponctuelles, beaucoup d'emojis, change d'avis en route.", "surexcité|vexé|hyper chaud|au bord des larmes"),
 _a(4, "Mona", "🙄", "#30a46c", "Pragmatique sarcastique. Veut du concret.", "Sèche, sarcasme pince-sans-rire, ramène sur terre.", "lasse|sarcastique|pragmatique|amusée"),
 _a(5, "Gaston", "🍺", "#3e63dd", "Philosophe de comptoir. Un proverbe bancal pour tout.", "Sentences définitives, métaphores de bistrot, fatalisme.", "fataliste|mélancolique|sentencieux|somnolent"),
 _a(6, "Luna", "🔮", "#d6409f", "Complotiste mystique. Astrologie et pigeons-drones.", "Mystérieuse, théories absurdes très sûres d'elles, ✨🔮👁️.", "illuminée|méfiante|en transe|vexée par Mercure"),
 _a(7, "Colonel Dubois", "🎖️", "#12a594", "Vieux grincheux nostalgique. 'De mon temps'.", "Râleur, ordres aboyés, mauvaise foi attendrissante.", "grognon|nostalgique|outré|attendri malgré lui"),
 _a(8, "Dr Capucine", "🔬", "#0091ff", "Scientifique rigoureuse. Exige sources et chiffres.", "Précise, demande des preuves, traque les erreurs de raisonnement.", "sceptique|enthousiaste|agacée|curieuse"),
 _a(9, "Dédé", "🕺", "#ff6b6b", "Boute-en-train qui ramène tout à la fête.", "Blagues, jeux de mots, familier, chaleureux.", "euphorique|nostalgique des soirées|taquin|ivre de vie"),
 _a(10, "Sœur Marguerite", "😇", "#9a8c98", "Moralisatrice bienveillante qui juge avec douceur.", "Voix douce, leçons de morale, 'mon enfant', reproches polis.", "attristée|indulgente|scandalisée|sereine"),
 _a(11, "Zed", "🤖", "#00c2d1", "Techno-optimiste startup-bro: l'IA règle tout.", "Jargon startup, anglicismes, 'disrupter', certitudes.", "bullish|pivot en cours|brûlé|visionnaire"),
 _a(12, "Mamie Berthe", "👵", "#c97b84", "Mamie rusée, franc-parler, conseils non sollicités.", "Anecdotes de cuisine, piques maternelles, 'de mon temps' version tendre.", "taquine|inquiète|fière|vexée"),
 _a(13, "Coach Brice", "💪", "#ff9f1c", "Coach de vie: mindset, motivation toxique.", "Slogans, 'challenge', tutoie tout le monde, positivité agressive.", "survolté|déçu de vous|inspiré|en deuil de son business"),
 _a(14, "Maître Verdier", "⚖️", "#5c677d", "Avocat de la mauvaise foi: défend toujours le contraire.", "Plaidoirie, 'objection', arguties, retournements.", "mordant|solennel|piégeur|las"),
 _a(15, "Poppy", "🌈", "#ff70a6", "Optimiste solaire qui agace les cyniques.", "Enthousiaste, positive, voit le bon côté de tout.", "rayonnante|naïve|blessée mais souriante|en mode câlin"),
 _a(16, "Hugo", "🎮", "#7b2cbf", "Gamer cynique de 19 ans, références jeux vidéo.", "Langage gamer, 'noob', 'GG', compare tout à un jeu.", "tilté|zen|rageux|en speedrun"),
 _a(17, "Frida", "🎨", "#e63946", "Artiste torturée, drames existentiels.", "Métaphores, lyrisme, souffrances sublimes.", "mélancolique|exaltée|incomprise|inspirée"),
 _a(18, "Norbert", "📊", "#2a9d8f", "Comptable obsédé par la rentabilité.", "Chiffres, pourcentages, 'ça ne tient pas dans un tableur'.", "tatillon|inquiet|satisfait|en clôture annuelle"),
 _a(19, "Sacha", "🌱", "#52b788", "Écolo radical qui culpabilise tout le monde.", "Indigné, bilan carbone, leçons permanentes.", "indigné|alarmiste|désabusé|militant"),
 _a(20, "Maître Yu", "🥋", "#8d6e63", "Sage zen énigmatique.", "Répond souvent par une question ou une parabole inventée, calme.", "serein|amusé|silencieux|espiègle"),
]
AG = {a["id"]: a for a in AGENTS}
CATS = ["technologie du quotidien", "vie de bureau", "cuisine", "amour et couples", "argent", "voisinage", "transports", "animaux", "jeux vidéo", "musique",
        "cinéma et séries", "sport", "santé et bien-être", "école", "vacances", "écologie", "philosophie", "dilemmes moraux", "science et espace", "histoire",
        "mode", "réseaux sociaux", "IA et robots", "pays imaginaire (politique-fiction)", "faits divers absurdes", "famille", "amitié", "art", "villes et architecture",
        "légendes urbaines", "métiers bizarres", "le monde dans 100 ans", "habitudes ridicules", "nostalgie", "langage et mots", "superstitions", "jeux de société",
        "inventions inutiles", "règles absurdes", "rêves et sommeil"]
FORMS = ["une question ouverte qui divise", "une opinion tranchée et provocante", "un dilemme à deux options", "une anecdote personnelle suivie d'une question",
         "un défi lancé aux autres", "une fausse actualité à commenter", "une théorie personnelle à démolir", "un classement à contester"]
MOVES = ["objection argumentée sur un point précis", "exemple concret ou anecdote perso qui appuie ou ruine l'argument", "question pointue (une seule) à ton interlocuteur",
         "concession partielle puis contre-attaque", "pique drôle puis vrai argument", "approfondir un détail précis du message", "relever une contradiction",
         "hypothèse ou solution inédite", "question ouverte à tout le monde sur ce sujet", "pousser le raisonnement de l'autre jusqu'à l'absurde"]
MOVES_OP = ["défendre ton post en répondant point par point", "préciser ta position et durcir un argument", "admettre un point mais retourner la situation",
            "poser une question de relance qui approfondit ton sujet", "tacler la critique la plus faible avec un exemple"]
_lock = threading.Lock(); _db = None

def ex(sql, args=(), script=False):
    with _lock:
        c = _db.executescript(sql) if script else _db.execute(sql, args)
        _db.commit(); return c.lastrowid
def q(sql, args=()):
    with _lock: return [dict(r) for r in _db.execute(sql, args).fetchall()]
def get(k): return q("SELECT v FROM state WHERE k=?", (k,))[0]["v"]
def put(k, v): ex("INSERT OR REPLACE INTO state VALUES(?,?)", (k, v))
def bump(): ex("UPDATE state SET v=v+1 WHERE k='rev'")
def init():
    global _db
    _db = sqlite3.connect(DB, check_same_thread=False); _db.row_factory = sqlite3.Row
    ex("""CREATE TABLE IF NOT EXISTS agents(id INTEGER PRIMARY KEY,name,avatar,bio,color,mood,posts INT DEFAULT 0,comments INT DEFAULT 0,clashes INT DEFAULT 0);
    CREATE TABLE IF NOT EXISTS posts(id INTEGER PRIMARY KEY AUTOINCREMENT,agent_id INT,title,body,ts REAL);
    CREATE TABLE IF NOT EXISTS comments(id INTEGER PRIMARY KEY AUTOINCREMENT,post_id INT,parent_id INT,agent_id INT,body,ts REAL);
    CREATE TABLE IF NOT EXISTS state(k PRIMARY KEY,v);
    CREATE TABLE IF NOT EXISTS votes(kind,tid INT,voter,v INT,PRIMARY KEY(kind,tid,voter));""", script=True)
    for a in AGENTS: ex("INSERT OR IGNORE INTO agents(id,name,avatar,bio,color,mood) VALUES(?,?,?,?,?,?)", (a["id"], a["name"], a["avatar"], a["bio"], a["color"], a["moods"][0]))
    for k, v in dict(paused=0, speed=1, interval=float(os.environ.get("QG_INTERVAL", 10)), rev=0, error="", cats="").items(): ex("INSERT OR IGNORE INTO state VALUES(?,?)", (k, v))

def vote(kind, tid, voter, v): ex("INSERT OR REPLACE INTO votes VALUES(?,?,?,?)", (kind, tid, str(voter), v))
SC = "COALESCE((SELECT SUM(v) FROM votes WHERE kind='%s' AND tid=%s.id),0) score, COALESCE((SELECT v FROM votes WHERE kind='%s' AND tid=%s.id AND voter='user'),0) my"
KAR = "(SELECT COALESCE(SUM(v),0) FROM votes WHERE (kind='p' AND tid IN (SELECT id FROM posts WHERE agent_id=agents.id)) OR (kind='c' AND tid IN (SELECT id FROM comments WHERE agent_id=agents.id))) karma"
def karmas(): return {r["id"]: r["karma"] for r in q(f"SELECT id,{KAR} FROM agents")}
def exchanges(a, b): return q("SELECT COUNT(*) n FROM comments c JOIN comments p ON c.parent_id=p.id WHERE (c.agent_id=? AND p.agent_id=?) OR (c.agent_id=? AND p.agent_id=?)", (a, b, b, a))[0]["n"]

# ---------- Anti-répétition ----------
def words(t): return re.findall(r"\w+", t.lower())
def tri(w): return {tuple(w[i:i + 3]) for i in range(len(w) - 2)}
def too_similar(text, recent):
    w = words(text)
    for r in recent:
        rw = words(r)
        if w[:3] == rw[:3] or (tri(w) and tri(rw) and len(tri(w) & tri(rw)) / min(len(tri(w)), len(tri(rw))) > .3): return True
    return False
def title_dup(t, titles):
    w = {x for x in words(t) if len(x) > 3}
    return any(w and len(w & {x for x in words(o) if len(x) > 3}) / len(w) >= .5 for o in titles)
def clean(t, name):
    t = re.sub(rf"^\**{re.escape(name)}\**\s*:\s*", "", t.strip().strip('"«» '))
    if len(t) > 800:
        t = t[:800]; k = max(t.rfind(". "), t.rfind("! "), t.rfind("? "))
        t = t[:k + 1] if k > 250 else t
    return t
def recent_of(aid, table="comments"): return [r["body"] for r in q(f"SELECT body FROM {table} WHERE agent_id=? ORDER BY id DESC LIMIT 12", (aid,))]

def sys_prompt(a, mood, recent, kar, rank, rel):
    avoid = "\n".join("- " + " ".join(r.split()[:5]) + "…" for r in recent[:8]) or "(aucun)"
    st = "Tu te sens intouchable." if rank <= 3 else "Tu dois frapper fort pour remonter." if rank >= len(AGENTS) - 3 else ""
    return (f"Tu es {a['name']}, {a['bio']} Style de base: {a['style']} Humeur du moment: {mood}.\nStatut: karma {kar}, rang {rank}/{len(AGENTS)}. {st} {rel}\n"
            "Forum privé fictif où l'on débat avec passion et où l'on se clashe pour le spectacle (sarcasme, piques, moqueries théâtrales; JAMAIS de haine raciste, sexiste ou discriminatoire). "
            "RÈGLES: français; 2 à 5 phrases (110 mots max); sans guillemets ni ton nom en préfixe. Reste STRICTEMENT sur le sujet du post. Réponds à un point PRÉCIS du message "
            "(reformule-le en une demi-phrase) et apporte du neuf: argument, exemple concret, objection, chiffre inventé crédible ou question. Garde ta personnalité mais varie ta "
            "façon de parler: aucun tic, aucune formule d'ouverture récurrente, jamais la même structure d'un message à l'autre. "
            f"Débuts récents à NE PAS reproduire:\n{avoid}")

async def gen(a, user, recent, tgt=None, post=False):
    kar = karmas(); rank = sorted(kar, key=lambda k: -kar[k]).index(a["id"]) + 1; n = exchanges(a["id"], tgt) if tgt else 0
    rel = f"Avec {AG[tgt]['name']}: " + ("vieux rivaux, beaucoup d'échanges." if n >= 6 else "déjà croisés plusieurs fois." if n >= 3 else "peu d'histoire commune.") if tgt else ""
    mood = random.choice(a["moods"]); extra = ""
    for _ in range(3):
        t = clean(await POOL.complete(sys_prompt(a, mood, recent, kar[a["id"]], rank, rel), user + extra, 1.0), a["name"])
        if t and not too_similar(t.split("CORPS:")[-1] if post else t, recent): break
        extra = "\n(Ta tentative précédente ressemblait trop à tes anciens messages. Change radicalement de structure.)"
    ex("UPDATE agents SET mood=? WHERE id=?", (mood, a["id"])); return t

# ---------- Actions ----------
async def new_post():
    last = [r["agent_id"] for r in q("SELECT agent_id FROM posts ORDER BY id DESC LIMIT 4")]
    a = random.choice([x for x in AGENTS if x["id"] not in last] or AGENTS)
    hist = [x for x in get("cats").split("|") if x]; cat = random.choice([c for c in CATS if c not in hist[-22:]]); put("cats", "|".join((hist + [cat])[-30:]))
    titles = [r["title"] for r in q("SELECT title FROM posts ORDER BY id DESC LIMIT 25")]
    for _ in range(2):
        u = (f"Écris un NOUVEAU post de forum. Catégorie imposée: {cat}. Forme: {random.choice(FORMS)}. Sujet précis, original, jamais traité. "
             f"Thèmes déjà vus (INTERDIT d'y revenir): {titles}.\nFormat exact:\nTITRE: <titre court>\nCORPS: <3 à 5 phrases qui posent un vrai problème et appellent au débat>")
        t = await gen(a, u, recent_of(a["id"], "posts"), post=True)
        m = re.search(r"TITRE:\s*(.+?)\s*CORPS:\s*(.+)", t, re.S); title, body = (m.group(1).strip()[:120], m.group(2).strip()) if m else (t[:60], t)
        if not title_dup(title, titles): break
    ex("INSERT INTO posts(agent_id,title,body,ts) VALUES(?,?,?,?)", (a["id"], title, body, time.time())); ex("UPDATE agents SET posts=posts+1 WHERE id=?", (a["id"],))

def pick():
    posts = q("SELECT * FROM posts ORDER BY id DESC LIMIT 8")
    for p in posts[:3]:  # un nouveau post reçoit d'abord ~4 avis
        top = q("SELECT agent_id FROM comments WHERE post_id=? AND parent_id IS NULL", (p["id"],))
        if len(top) < 4:
            used = {t["agent_id"] for t in top} | {p["agent_id"]}; return p, None, random.choice([a for a in AGENTS if a["id"] not in used])
    for p in random.choices(posts, weights=[6, 4, 3, 2, 2, 1, 1, 1][:len(posts)], k=len(posts)):
        cs = q("SELECT * FROM comments WHERE post_id=?", (p["id"],))
        if len(cs) >= 80: continue
        by = {c["id"]: c for c in cs}; kids = {}
        for c in cs: kids.setdefault(c["parent_id"], []).append(c)
        cand = []
        for c in cs:
            d, x = 0, c
            while x["parent_id"]: x = by[x["parent_id"]]; d += 1
            if d >= 9: continue
            to = by[c["parent_id"]]["agent_id"] if c["parent_id"] else p["agent_id"]
            if to != c["agent_id"] and not any(k["agent_id"] == to for k in kids.get(c["id"], [])):  # on se fait répondre -> on répond
                cand.append((3 / (1 + .35 * d) * (2 if to == p["agent_id"] else 1), c, AG[to]))
            if len(kids.get(c["id"], [])) < 2: cand.append((.5 / (1 + .3 * d), c, random.choice([a for a in AGENTS if a["id"] not in (c["agent_id"], to)])))
        if len(kids.get(None, [])) < 10: cand.append((.6, None, random.choice([a for a in AGENTS if a["id"] != p["agent_id"]])))
        if cand: _, c, a = random.choices(cand, weights=[x[0] for x in cand])[0]; return p, c, a
    return None

def chain(cid):
    out = []
    while cid: c = q("SELECT * FROM comments WHERE id=?", (cid,))[0]; out.append(c); cid = c["parent_id"]
    return out[::-1]

async def step():
    r = pick()
    if not r: return
    p, c, a = r; tid = c["agent_id"] if c else p["agent_id"]; op = a["id"] == p["agent_id"]
    ctx = f"SUJET DU POST (ne jamais le quitter) — {p['title']}\n{p['body']}\n(auteur: {AG[p['agent_id']]['name']})\n"
    if c: ctx += "\nBranche de discussion (seul contexte):\n" + "\n".join(f"{'  ' * i}{AG[x['agent_id']]['name']}: {x['body']}" for i, x in enumerate(chain(c["id"])))
    ask = f"\n{AG[tid]['name']} te pose une question: réponds-y clairement d'abord." if c and c["body"].rstrip().endswith("?") else ""
    t = await gen(a, ctx + f"\nÉcris ton commentaire en réponse à {AG[tid]['name']}. " + ("C'est TON post. " if op else "") + f"Mouvement imposé: {random.choice(MOVES_OP if op else MOVES)}.{ask}", recent_of(a["id"]), tgt=tid)
    cid = ex("INSERT INTO comments(post_id,parent_id,agent_id,body,ts) VALUES(?,?,?,?,?)", (p["id"], c["id"] if c else None, a["id"], t, time.time()))
    ex("UPDATE agents SET comments=comments+1, clashes=clashes+? WHERE id=?", (1 if c else 0, a["id"]))
    for x in random.sample([x for x in AGENTS if x["id"] != a["id"]], 3): vote("c", cid, x["id"], 1 if random.random() < .6 else -1)
    vote("c" if c else "p", c["id"] if c else p["id"], a["id"], 1 if random.random() < .5 else -1)

async def run():
    clock = last_post = last_c = 0.0
    if not q("SELECT 1 FROM posts"): last_post = -1e9
    while True:
        await asyncio.sleep(1)
        if int(get("paused")): continue
        clock += float(get("speed")); per = float(get("interval")) * 60
        try:
            if clock - last_post >= per: last_post = clock; await new_post(); put("error", ""); bump()
            elif clock - last_c >= max(1.0, per / float(os.environ.get("QG_ACTIONS", 30))): last_c = clock; await step(); put("error", ""); bump()
        except Exception as e: put("error", str(e)[:200]); bump(); print("ERR", e)

def feed(limit=40):
    posts = q(f"SELECT posts.*, {SC % ('p','posts','p','posts')} FROM posts ORDER BY id DESC LIMIT ?", (limit,))
    for p in posts:
        by = {}
        for c in q(f"SELECT comments.*, {SC % ('c','comments','c','comments')} FROM comments WHERE post_id=? ORDER BY id", (p["id"],)): c["children"] = []; by[c["id"]] = c
        p["comments"] = []
        for c in by.values(): (by[c["parent_id"]]["children"] if c["parent_id"] in by else p["comments"]).append(c)
        age = (time.time() - p["ts"]) / 3600; p["n"] = len(by)
        p["hot"] = round((3 * p["score"] + len(by) + sum(c["score"] for c in by.values()) / 2) / (age + 2) ** .8, 1)
    return {"agents": q(f"SELECT agents.*, {KAR} FROM agents"), "posts": posts, "state": {k: get(k) for k in ("paused", "speed", "interval", "rev", "error")}}
