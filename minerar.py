import asyncio
from pytok.tiktok import PyTok

TERMOS_OURO = [
    "estafa historia real usa",
    "robo de salario estados unidos",
    "multa irs latinos",
    "fraude en estados unidos",
    "derechos laborales usa",
    "psicologia oscura datos"
]

async def main():
    candidatos = []
    async with PyTok(headless=True) as api:
        for termo in TERMOS_OURO:
            async for video in api.search.videos(termo, count=10):
                d = video.as_dict
                views = d.get("stats", {}).get("playCount", 0)
                segs = max(d.get("authorStats", {}).get("followerCount", 1), 1)
                duracao = d.get("video", {}).get("duration", 0)
                score = round(views / segs, 1)

                if duracao >= 55 and views >= 10000:
                    desc = d.get("desc", "").replace("\n", " ")[:180]
                    candidatos.append((score, views, termo, desc))

    candidatos.sort(reverse=True)

    with open("top3_hoje.txt", "w", encoding="utf-8") as f:
        f.write("TOP 3 TEMAS VIRAIS DE HOJE (EUA):\n\n")
        for i, (score, views, termo, desc) in enumerate(candidatos[:3], 1):
            f.write(f"{i}. [Viral Score: {score}x | Views: {views}] ({termo})\n")
            f.write(f"Gancho/Tema: {desc}\n\n")

if __name__ == "__main__":
    asyncio.run(main())
