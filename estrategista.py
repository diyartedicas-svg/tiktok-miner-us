import re
from datetime import datetime

def ler_arquivo(nome):
    try:
        with open(nome, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return ""

def extrair_metricas_canais(texto):
    canais = {}
    blocos = texto.split("CANAL: @")[1:]
    for b in blocos:
        linhas = b.splitlines()
        nome = linhas[0].split("|")[0].strip().lower()
        media_match = re.search(r"Media dos ultimos \d+ videos:\s*([\d,]+)", b)
        media = int(media_match.group(1).replace(",", "")) if media_match else 0

        videos = re.findall(
            r"\d+\.\s+\[.*?\|\s*(\d+)s\]\s*([\d,]+)\s*views\s*\|\s*Engaj:\s*([\d.]+)%\s*\|\s*Shares:\s*(\d+).*?\n\s*Tema:\s*(.*)",
            b
        )
        canais[nome] = {
            "media": media,
            "videos": [
                {
                    "duracao": int(v[0]),
                    "views": int(v[1].replace(",", "")),
                    "engaj": float(v[2]),
                    "shares": int(v[3]),
                    "tema": v[4]
                } for v in videos
            ]
        }
    return canais

def extrair_virais(texto):
    virais = []
    itens = re.findall(
        r"\d+\.\s+\[Score:\s*([\d.]+)x\s*\|\s*Views:\s*(\d+)\s*\|\s*(\d+)s.*?\]\s*\((.*?)\)\nCanal:\s*(.*?)\s*\|\s*Link:\s*(.*?)\nGancho/Tema:\s*(.*)",
        texto
    )
    for it in itens:
        virais.append({
            "score": float(it[0]),
            "views": int(it[1]),
            "duracao": int(it[2]),
            "tag": it[3],
            "canal": it[4],
            "link": it[5],
            "tema": it[6]
        })
    return virais

def gerar_plano_canal(nome, dados_canal, virais_nicho):
    saida = [
        f"ENGENHARIA EXECUTIVA @{nome.upper()} ({datetime.now().strftime('%d/%m/%Y')})\n",
        "=" * 60 + "\n\n"
    ]

    vids = dados_canal.get("videos", []) if dados_canal else []
    media = dados_canal.get("media", 0) if dados_canal else 0

    saida.append("1. AUDITORIA DO MEU CANAL:\n")
    if not vids:
        saida.append("- Canal recem-iniciado ou sem videos publicos suficientes ainda.\n\n")
    else:
        media_engaj = round(sum(v["engaj"] for v in vids) / len(vids), 2)
        curtos = [v for v in vids if v["duracao"] < 60]
        melhor = max(vids, key=lambda x: x["views"])

        if vids[0]["views"] >= media:
            saida.append(f"[OK] EM ALTA: Ultimo video ({vids[0]['views']:,} views) superou sua media ({media:,}).\n")
        else:
            saida.append(f"[CORRIGIR] ABAIXO DA MEDIA: Ultimo video ({vids[0]['views']:,} views vs media {media:,}). Reforcar choque visual no segundo 0.0.\n")

        if curtos:
            saida.append(f"[ALERTA MONETIZACAO] {len(curtos)} video(s) abaixo de 60s. Travar roteiro acima de 68s.\n")
        else:
            saida.append("[OK] MONETIZACAO: 100% dos videos recentes acima de 60s.\n")

        if media_engaj < 3.0:
            saida.append(f"[MELHORAR] Engajamento em {media_engaj}%. Inserir pergunta polarizadora 10s antes do fim.\n")
        else:
            saida.append(f"[OK] AUTORIDADE: Engajamento forte em {media_engaj}%.\n")

        saida.append(f"- Seu campeao recente: '{melhor['tema']}' ({melhor['views']:,} views)\n\n")

    saida.append("2. CRUZAMENTO COM VIRAIS DO SEU NICHO (EUA / ULTIMOS 30 DIAS):\n")
    if virais_nicho:
        for idx, v in enumerate(virais_nicho[:2], 1):
            saida.append(f"Oportunidade #{idx} ({v['tag']} | {v['views']:,} views | Score {v['score']}x):\n")
            saida.append(f"- Tema/Gancho: {v['tema']}\n")
            saida.append(f"- Link de estudo: {v['link']}\n\n")
        saida.append("ORDEM PARA O CLAUDE: Modelar a Oportunidade #1 com a identidade 2D/3D deste canal, abertura escura + zoom, legenda 72px, 70-80s e Loop Infinito.\n")
    else:
        saida.append("- Sem virais novos na janela de 30 dias. Replicar estrutura do campeao recente do canal.\n")

    with open(f"ataque_{nome}.txt", "w", encoding="utf-8") as f:
        f.writelines(saida)

def main():
    txt_canais = ler_arquivo("relatorio_meus_canais.txt")
    canais = extrair_metricas_canais(txt_canais)

    for canal in ["miguelybeto", "inkrediblehistory"]:
        txt_virais = ler_arquivo(f"virais_{canal}.txt")
        virais = extrair_virais(txt_virais)
        gerar_plano_canal(canal, canais.get(canal), virais)

if __name__ == "__main__":
    main()
