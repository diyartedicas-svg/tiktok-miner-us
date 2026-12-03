import asyncio
from pytok.tiktok import PyTok

TERMOS_OURO = [
    "estafas usa",
    "dinero usa",
    "credito usa",
    "multas usa",
    "impuestos irs",
    "leyes usa"
]

async def main():
    candidatos = []
    async with PyTok(headless=True) as api:
        for termo in TERMOS_OURO:
            try:
                async for video in api.search(termo).videos(count=15):
                    d = await video.info()
                    views = d.get("stats", {}).get("playCount", 0)
                    segs = max(d.get("authorStats", {}).get("followerCount", 1), 1)
                    duracao = d.get("video", {}).get("duration", 0)
                    score = round(views / segs, 1)

                    if views >= 5000:
                        desc = d.get("desc", "").replace("\n", " ")[:180]
                        candidatos.append((score, views, duracao, termo, desc))
            except Exception as e:
                print(f"Aviso ao buscar '{termo}': {e}")

    candidatos.sort(reverse=True)

    with open("top3_hoje.txt", "w", encoding="utf-8") as f:
        f.write("TOP 5 TEMAS VIRAIS DE HOJE (EUA):\n\n")
        if not candidatos:
            f.write("Bloqueio temporario de busca sem login. Rodar via hashtag.\n")
        for i, (score, views, duracao, termo, desc) in enumerate(candidatos[:5], 1):
            f.write(f"{i}. [Score: {score}x | Views: {views} | {duracao}s] ({termo})\n")
            f.write(f"Gancho/Tema: {desc}\n\n")

if __name__ == "__main__":
    asyncio.run(main())
