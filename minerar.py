import asyncio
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
                        desc = d.get("desc", "").replace("\n", " ")[:180]
                        candidatos.append((score, views, duracao, f"#{tag}", desc))
            except Exception as e:
                print(f"Aviso na hashtag #{tag}: {e}")

    candidatos.sort(reverse=True)

    with open("top3_hoje.txt", "w", encoding="utf-8") as f:
        f.write("TOP 5 TEMAS VIRAIS DE HOJE (EUA - VIA HASHTAGS):\n\n")
        if not candidatos:
            f.write("Nenhum video coletado. Verificar trending.\n")
        for i, (score, views, duracao, tag, desc) in enumerate(candidatos[:5], 1):
            f.write(f"{i}. [Score: {score}x | Views: {views} | {duracao}s] ({tag})\n")
            f.write(f"Gancho/Tema: {desc}\n\n")

if __name__ == "__main__":
    asyncio.run(main())
