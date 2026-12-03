import asyncio
from datetime import datetime, timedelta
from pytok.tiktok import PyTok

NICHOS = {
    "miguelybeto": [
        "latinosenusa",
        "hispanosenusa",
        "estafas",
        "finanzaspersonales",
        "trabajosenusa",
        "impuestosusa"
    ],
    "inkrediblehistory": [
        "weirdhistory",
        "crazyhistory",
        "historyfacts",
        "untoldhistory",
        "todayilearned",
        "truestory"
    ]
}

CANAIS_MODELO_INGLES = ["ricksclips", "acurioustwist", "mildlyelsewhere", "inkredible88"]

async def minerar_nicho(api, nome_canal, hashtags, limite_data):
    candidatos = []
    base_url = "https://tiktok.com" + "/"

    for tag in hashtags:
        try:
            async for video in api.hashtag(name=tag).videos(count=20):
                d = await video.info()
                views = d.get("stats", {}).get("playCount", 0)
                segs = max(d.get("authorStats", {}).get("followerCount", 1), 1)
                duracao = d.get("video", {}).get("duration", 0)
                timestamp = d.get("createTime", 0)

                if not timestamp:
                    continue

                dt_video = datetime.fromtimestamp(timestamp)
                score = round(views / segs, 1)

                if dt_video >= limite_data and duracao >= 55 and views >= 15000:
                    autor = d.get("author", {}).get("uniqueId", "desconhecido")
                    vid_id = d.get("id", "")
                    url = f"{base_url}@{autor}/video/{vid_id}"
                    data_pub = dt_video.strftime("%d/%m/%Y")
                    desc = d.get("desc", "").replace("\n", " ")[:180]
                    candidatos.append((score, views, duracao, data_pub, f"#{tag}", autor, url, desc))
        except Exception as e:
            print(f"[{nome_canal}] Aviso na hashtag #{tag}: {e}")

    if nome_canal == "inkrediblehistory":
        for modelo in CANAIS_MODELO_INGLES:
            try:
                async for video in api.user(username=modelo).videos(count=10):
                    d = await video.info()
                    views = d.get("stats", {}).get("playCount", 0)
                    duracao = d.get("video", {}).get("duration", 0)
                    timestamp = d.get("createTime", 0)
                    if timestamp and duracao >= 55 and views >= 15000:
                        dt_video = datetime.fromtimestamp(timestamp)
                        if dt_video >= limite_data:
                            vid_id = d.get("id", "")
                            url = f"{base_url}@{modelo}/video/{vid_id}"
                            data_pub = dt_video.strftime("%d/%m/%Y")
                            desc = d.get("desc", "").replace("\n", " ")[:180]
                            candidatos.append((150.0, views, duracao, data_pub, f"@{modelo}", modelo, url, desc))
            except Exception as e:
                print(f"Aviso canal modelo @{modelo}: {e}")

    candidatos.sort(reverse=True)

    with open(f"virais_{nome_canal}.txt", "w", encoding="utf-8") as f:
        f.write(f"TOP VIRAIS RECENTES - @{nome_canal.upper()} (ULTIMOS 30 DIAS):\n\n")
        if not candidatos:
            f.write("Nenhum video recente acima de 55s encontrado nesta rodada.\n")
        for i, (score, views, duracao, data_pub, tag, autor, url, desc) in enumerate(candidatos[:5], 1):
            f.write(f"{i}. [Score: {score}x | Views: {views} | {duracao}s | Data: {data_pub}] ({tag})\n")
            f.write(f"Canal: @{autor} | Link: {url}\n")
            f.write(f"Gancho/Tema: {desc}\n\n")

async def main():
    limite_data = datetime.now() - timedelta(days=30)
    async with PyTok(headless=True) as api:
        for nome_canal, hashtags in NICHOS.items():
            await minerar_nicho(api, nome_canal, hashtags, limite_data)

if __name__ == "__main__":
    asyncio.run(main())
