import asyncio
from datetime import datetime
from pytok.tiktok import PyTok

HASHTAGS_OURO = [
    "latinosenusa",
    "hispanosenusa",
    "estafas",
    "finanzaspersonales",
    "trabajosenusa",
    "datospsicologicos"
]

async def main():
    candidatos = []
    async with PyTok(headless=True) as api:
        for tag in HASHTAGS_OURO:
            try:
                async for video in api.hashtag(name=tag).videos(count=15):
                    d = await video.info()
                    views = d.get("stats", {}).get("playCount", 0)
                    segs = max(d.get("authorStats", {}).get("followerCount", 1), 1)
                    duracao = d.get("video", {}).get("duration", 0)
                    score = round(views / segs, 1)

                    if views >= 10000:
                        autor = d.get("author", {}).get("uniqueId", "desconhecido")
                        vid_id = d.get("id", "")
                        url = f"https://tiktok.com@{autor}/video/{vid_id}"
                        timestamp = d.get("createTime", 0)
                        data_pub = datetime.fromtimestamp(timestamp).strftime("%d/%m/%Y") if timestamp else "N/A"
                        desc = d.get("desc", "").replace("\n", " ")[:180]
                        candidatos.append((score, views, duracao, data_pub, f"#{tag}", autor, url, desc))
            except Exception as e:
                print(f"Aviso na hashtag #{tag}: {e}")

    candidatos.sort(reverse=True)

    with open("top3_hoje.txt", "w", encoding="utf-8") as f:
        f.write("TOP 5 TEMAS VIRAIS DE HOJE (EUA - VIA HASHTAGS):\n\n")
        if not candidatos:
            f.write("Nenhum video coletado nesta rodada.\n")
        for i, (score, views, duracao, data_pub, tag, autor, url, desc) in enumerate(candidatos[:5], 1):
            f.write(f"{i}. [Score: {score}x | Views: {views} | {duracao}s | Data: {data_pub}] ({tag})\n")
            f.write(f"Canal: @{autor} | Link: {url}\n")
            f.write(f"Gancho/Tema: {desc}\n\n")

if __name__ == "__main__":
    asyncio.run(main())
