import asyncio
from datetime import datetime
from pytok.tiktok import PyTok

MEUS_CANAIS = [
    "miguelybeto",
    "inkrediblehistory"
]

async def main():
    linhas_relatorio = [
        f"RELATORIO DIARIO DOS MEUS CANAIS ({datetime.now().strftime('%d/%m/%Y %H:%M')})\n",
        "=" * 55 + "\n\n"
    ]

    async with PyTok(headless=True) as api:
        for canal in MEUS_CANAIS:
            try:
                user = api.user(username=canal)
                u_info = await user.info()
                stats_user = u_info.get("userInfo", {}).get("stats", {})
                seguidores = stats_user.get("followerCount", 0)
                total_likes = stats_user.get("heartCount", 0)

                linhas_relatorio.append(f"CANAL: @{canal} | Seguidores: {seguidores:,} | Likes Totais: {total_likes:,}\n")
                linhas_relatorio.append("-" * 55 + "\n")

                videos_dados = []
                async for video in user.videos(count=10):
                    d = await video.info()
                    st = d.get("stats", {})
                    views = st.get("playCount", 0)
                    likes = st.get("diggCount", 0)
                    coments = st.get("commentCount", 0)
                    shares = st.get("shareCount", 0)
                    duracao = d.get("video", {}).get("duration", 0)
                    ts = d.get("createTime", 0)
                    data_pub = datetime.fromtimestamp(ts).strftime("%d/%m") if ts else "--"
                    desc = d.get("desc", "").replace("\n", " ")[:75]

                    engajamento = round(((likes + coments + shares) / max(views, 1)) * 100, 2)
                    videos_dados.append((views, data_pub, duracao, engajamento, shares, desc))

                if videos_dados:
                    media_views = int(sum(v[0] for v in videos_dados) / len(videos_dados))
                    linhas_relatorio.append(f"Media dos ultimos {len(videos_dados)} videos: {media_views:,} views\n\n")
                    
                    for i, (views, data_pub, duracao, eng, shares, desc) in enumerate(videos_dados, 1):
                        status = "ACIMA DA MEDIA" if views > media_views else "Normal"
                        linhas_relatorio.append(
                            f"{i}. [{data_pub} | {duracao}s] {views:,} views | Engaj: {eng}% | Shares: {shares} ({status})\n"
                            f"   Tema: {desc}...\n"
                        )
                else:
                    linhas_relatorio.append("Nenhum video publico retornado nesta leitura.\n")

                linhas_relatorio.append("\n" + "=" * 55 + "\n\n")

            except Exception as e:
                linhas_relatorio.append(f"Erro ao ler @{canal}: {e}\n\n")

    with open("relatorio_meus_canais.txt", "w", encoding="utf-8") as f:
        f.writelines(linhas_relatorio)

if __name__ == "__main__":
    asyncio.run(main())
