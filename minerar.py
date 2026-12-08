import asyncio
import math
import re
from datetime import datetime, timedelta
from pytok.tiktok import PyTok

# ---------------------------------------------------------------------------
# CONFIGURAÇÃO
# Cada grupo = (idioma de origem, lista de hashtags, vídeos por hashtag, views mínimas)
# O conteúdo de outros idiomas entra como FONTE DE FORMATO/IDEIA: o roteiro é sempre
# nosso, em espanhol (Miguel y Beto / Dibudato) ou inglês (Inkredible), com fatos conferidos.
# ---------------------------------------------------------------------------
JANELA_DIAS = 14
DURACAO_MIN = 35
TOP_N = 15
PAUSA_ENTRE_BUSCAS = 2  # segundos, para não sobrecarregar o TikTok

FONTES = {
    "miguelybeto": [
        ("ES", ["latinosenusa", "hispanosenusa", "finanzaspersonales", "trabajosenusa", "impuestosusa",
                "creditoenusa", "tarjetadecredito", "deudas", "ahorro", "bienesraices", "inmigrantesenusa", "estafas"], 40, 15000),
        ("EN", ["personalfinance", "moneytok", "creditscore", "taxtok", "401k", "debtfree"], 30, 50000),
        ("PT", ["financaspessoais", "educacaofinanceira"], 25, 20000),
    ],
    "inkrediblehistory": [
        # Novo formato: histórias de suspense, regras absurdas e mistérios estilo @talesbyyoshi (Roblox 3D / What If)
        ("EN", ["inthistown", "inthisworld", "robloxstory", "weirdhistory", "untoldhistory", "scarystories", "whatif"], 35, 15000),
        # Histórias reais longas estilo @marshallgoodlooking (desastres, golpes, fugas, "a história real por trás do filme")
        ("EN", ["truestory", "historytok", "disaster", "heist", "prisonescape"], 25, 30000),
        ("ES", ["enestepueblo", "historiasbizarras", "misterios"], 25, 20000),
    ],
    "dibudato": [
        # Novo canal LATAM: humor ácido, verdades incômodas e histórias irônicas (Fantoches de Feltro)
        ("ES", ["humornegro", "verdadesincomodas", "datoscuriosos", "cosasdelavida", "trabajo", "dinero"], 30, 15000),
        ("EN", ["darkhumor", "showerthoughts", "unpopularopinion"], 25, 40000),
    ],
}

# Canais de referência acompanhados direto (além das hashtags): (idioma, @usuario)
CANAIS_MODELO = {
    "miguelybeto": [("ES", "finanzaspersonalesia"), ("ES", "finanzason"), ("ES", "dinero.pocoetico")],
    "inkrediblehistory": [("EN", "talesbyyoshi"), ("EN", "marshallgoodlooking"), ("EN", "hypothetical.animation"), ("EN", "ricksclips"), ("EN", "mildlyelsewhere")],
    "dibudato": [("ES", "31minutos"), ("ES", "finanzason")],
}
VIDEOS_POR_CANAL_MODELO = 15

# Transferibilidade para o público latino nos EUA (só Miguel y Beto)
PALAVRAS_EUA_UNIVERSAIS = [
    "credit*", "crédito*", "credito*", "score", "401k", "ira", "irs", "tax*", "impuesto*", "debt*", "deuda*", "dívida*", "divida*",
    "saving*", "ahorro*", "poupança*", "poupanca*", "scam*", "estafa*", "golpe*", "rent*", "renta*", "aluguel*", "paycheck*", "cheque*",
    "salário*", "salario*", "sueldo*", "quincena*", "tarjeta*", "cartão*", "cartao*", "credit card*", "bank*", "banco*", "budget*",
    "presupuesto*", "orçamento*", "interest*", "interés*", "interes*", "juros*", "invest*", "invert*", "dinero*", "money*", "dinheiro*",
    "mortgage*", "hipoteca*", "insurance*", "seguro*", "subasta*", "auction*", "herencia*", "inheritance*", "etf*", "finanz*", "financ*", "ahorr*", "deud*", "impuest*",
]

# Propaganda / venda (sai da lista em qualquer canal)
PALAVRAS_PROPAGANDA = [
    "link in bio", "link in my bio", "link en bio", "link en mi bio", "link na bio", "enlace en mi perfil", "our app",
    "nuestra app", "nosso app", "#ad ", "#ad,", "#sponsored", "#publi", "get yours", "use my code", "usa mi código", "promo code",
]

PALAVRAS_OUTRO_PAIS = [
    "fgts", "pix", "inss", "receita federal", "cpf", "mei", "irpf", "clt", "sat", "afore", "infonavit", "imss", "hacienda",
    "cuil", "afip", "monotributo", "sunat", "dian", "anses", "aguinaldo", "nómina mexicana", "uk", "hmrc", "isa", "canada",
    "rrsp", "tfsa", "australia", "super fund",
]
PESO_TRANSF = {"ALTA": 1.0, "MEDIA": 0.7, "BAIXA": 0.3}


def ler_feitos():
    """IDs de vídeos (ou links) já transformados em vídeo nosso, um por linha em feitos.txt."""
    try:
        with open("feitos.txt", "r", encoding="utf-8") as f:
            return {l.strip().split("/")[-1] for l in f if l.strip() and not l.startswith("#")}
    except FileNotFoundError:
        return set()


def num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def tem(texto, palavras):
    """Procura palavra inteira (sem pegar pedaço de outra palavra). Termo com * no fim vale como prefixo: invest* acha investing."""
    for p in palavras:
        fim = "" if p.endswith("*") else r"(?![a-z0-9áéíóúñãõç])"
        if re.search(r"(?<![a-z0-9áéíóúñãõç])" + re.escape(p.rstrip("*")) + fim, texto):
            return True
    return False


def transferibilidade(canal, idioma, desc):
    if canal != "miguelybeto":
        return "ALTA" if idioma == "EN" else "MEDIA"
    t = desc.lower()
    if tem(t, PALAVRAS_OUTRO_PAIS):
        return "BAIXA"
    if tem(t, PALAVRAS_EUA_UNIVERSAIS):
        return "ALTA"
    return "MEDIA"


def avaliar(d, canal, idioma, origem, limite_data, views_min, feitos, bonus=1.0):
    """Devolve o candidato ou None. Score = % de (salvos + compartilhamentos) sobre views × log10(views)."""
    stats = d.get("stats", {}) or {}
    views = num(stats.get("playCount"))
    salvos = num(stats.get("collectCount"))
    shares = num(stats.get("shareCount"))
    duracao = num((d.get("video", {}) or {}).get("duration"))
    ts = num(d.get("createTime"))
    vid_id = str(d.get("id", ""))
    if not ts or not vid_id or vid_id in feitos:
        return None
    dt = datetime.fromtimestamp(ts)
    if dt < limite_data or duracao < DURACAO_MIN or views < views_min:
        return None
    desc = (d.get("desc", "") or "").replace("\n", " ")[:180]
    if any(p in (d.get("desc", "") or "").lower() for p in PALAVRAS_PROPAGANDA):
        return None
    eng = (salvos + shares) / max(views, 1) * 100
    transf = transferibilidade(canal, idioma, desc)
    score = round(eng * math.log10(max(views, 10)) * PESO_TRANSF[transf] * bonus, 1)
    autor = (d.get("author", {}) or {}).get("uniqueId", "desconhecido")
    return {
        "id": vid_id, "score": score, "views": views, "duracao": duracao, "data": dt.strftime("%d/%m/%Y"),
        "origem": origem, "autor": autor, "url": f"https://tiktok.com/@{autor}/video/{vid_id}", "desc": desc,
        "idioma": idioma, "transf": transf, "eng": round(eng, 2),
    }


async def minerar_canal(api, canal, limite_data, feitos):
    candidatos = {}

    def guardar(c):
        if c and (c["id"] not in candidatos or c["score"] > candidatos[c["id"]]["score"]):
            candidatos[c["id"]] = c

    for idioma, hashtags, por_tag, views_min in FONTES[canal]:
        for tag in hashtags:
            try:
                async for video in api.hashtag(name=tag).videos(count=por_tag):
                    d = await video.info()
                    guardar(avaliar(d, canal, idioma, f"#{tag}", limite_data, views_min, feitos))
            except Exception as e:
                print(f"[{canal}] Aviso na hashtag #{tag}: {e}")
            await asyncio.sleep(PAUSA_ENTRE_BUSCAS)

    for idioma, usuario in CANAIS_MODELO.get(canal, []):
        try:
            async for video in api.user(username=usuario).videos(count=VIDEOS_POR_CANAL_MODELO):
                d = await video.info()
                guardar(avaliar(d, canal, idioma, f"@{usuario}", limite_data, 15000, feitos, bonus=1.2))
        except Exception as e:
            print(f"[{canal}] Aviso no canal modelo @{usuario}: {e}")
        await asyncio.sleep(PAUSA_ENTRE_BUSCAS)

    lista = sorted(candidatos.values(), key=lambda c: c["score"], reverse=True)

    with open(f"virais_{canal}.txt", "w", encoding="utf-8") as f:
        f.write(f"TOP VIRAIS RECENTES - @{canal.upper()} (ULTIMOS {JANELA_DIAS} DIAS, TODOS OS IDIOMAS):\n")
        f.write("Score = % de salvos+compartilhamentos sobre views x log10(views) x peso de transferibilidade.\n")
        f.write("Idioma diferente do canal = usar so formato/ideia; roteiro proprio com fatos conferidos.\n\n")
        if not lista:
            f.write(f"Nenhum video recente acima de {DURACAO_MIN}s encontrado nesta rodada.\n")
        for i, c in enumerate(lista[:TOP_N], 1):
            f.write(f"{i}. [Score: {c['score']}x | Views: {c['views']} | {c['duracao']}s | Data: {c['data']} | "
                    f"Idioma: {c['idioma']} | Transf: {c['transf']} | Salvos+Comp: {c['eng']}%] ({c['origem']})\n")
            f.write(f"Canal: @{c['autor']} | Link: {c['url']}\n")
            f.write(f"Gancho/Tema: {c['desc']}\n\n")

    print(f"[{canal}] Concluido! {len(lista[:TOP_N])} virais salvos em virais_{canal}.txt")


async def main():
    limite_data = datetime.now() - timedelta(days=JANELA_DIAS)
    feitos = ler_feitos()
    async with PyTok() as api:
        for canal in FONTES.keys():
            print(f"Minerando @{canal}...")
            await minerar_canal(api, canal, limite_data, feitos)


if __name__ == "__main__":
    asyncio.run(main())
