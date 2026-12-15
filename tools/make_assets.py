#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) com PIL.

Cena: funil de cobre de funilaria com quatro bocas (loja, site,
marketplace, WhatsApp) despejando moedas; as moedas caindo são o
elemento animado do GIF. Dados reais da demo do agente.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from ponte_vendas import core  # noqa: E402

RAIZ = os.path.join(os.path.dirname(__file__), "..")
L, A = 820, 460
BOCAS = [("loja", 4), ("site", 4), ("marketplace", 3), ("whatsapp", 2)]
ANEIS = [("#c97b4a", "visita · 12"), ("#b4652f", "carrinho · 10"),
         ("#9c5226", "pedido · 8"), ("#7e3f1c", "pago · 7"),
         ("#5f2d12", "enviado · 2")]


def fonte(tamanho, negrito=False):
    nomes = ["DejaVuSerif-Bold.ttf" if negrito else "DejaVuSerif.ttf",
             "DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf"]
    for nome in nomes:
        caminho = "/usr/share/fonts/truetype/dejavu/" + nome
        if os.path.exists(caminho):
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def cena(t):
    """t em 0..1: altura das moedas caindo das bocas para o funil."""
    d = core.demo()
    img = Image.new("RGB", (L, A), (233, 220, 195))
    dr = ImageDraw.Draw(img)
    for x in range(0, L, 120):  # tábuas da parede da funilaria
        dr.line([(x, 0), (x, A)], fill=(226, 208, 174), width=2)
    dr.text((26, 18), "ARA 634 — Ponte de Vendas", font=fonte(29, True),
            fill=(74, 44, 20))
    dr.text((26, 54), f"{d['total_registros']} registros · "
            f"{d['vendas_confirmadas']} vendas · receita {d['receita']} · "
            f"ticket {d['ticket_medio']}", font=fonte(16),
            fill=(122, 90, 58))
    # bocas por canal
    for i, (nome, n) in enumerate(BOCAS):
        x = 70 + i * 185
        dr.polygon([(x - 62, 92), (x + 62, 92), (x + 34, 138), (x - 34, 138)],
                   fill=(110, 68, 35), outline=(74, 44, 20), width=3)
        dr.text((x, 98), nome, font=fonte(15, True), fill=(255, 244, 224),
                anchor="ma")
        dr.text((x, 116), str(n), font=fonte(15, True),
                fill=(240, 217, 181), anchor="ma")
        # moeda caindo (deslocada por canal)
        fase = (t + i * 0.23) % 1.0
        cy = 142 + int(38 * fase)
        cx = x + int((410 - x) * fase * 0.55)
        dr.ellipse([cx - 11, cy - 11, cx + 11, cy + 11],
                   fill=(217, 164, 65), outline=(156, 107, 30), width=2)
        dr.text((cx, cy - 8), "$", font=fonte(13, True), fill=(122, 77, 14),
                anchor="ma")
    # anéis de cobre do funil, estreitando
    y = 186
    for i, (cor, rotulo) in enumerate(ANEIS):
        meia = 300 - i * 42
        cor_rgb = tuple(int(cor[j:j + 2], 16) for j in (1, 3, 5))
        dr.polygon([(410 - meia, y), (410 + meia, y),
                    (410 + meia - 30, y + 34), (410 - meia + 30, y + 34)],
                   fill=cor_rgb, outline=(74, 44, 20), width=2)
        for rx in (410 - meia + 22, 410 + meia - 22):  # rebites
            dr.ellipse([rx - 4, y + 13, rx + 4, y + 21], fill=(61, 36, 16))
        dr.text((410, y + 7), rotulo, font=fonte(16, True),
                fill=(255, 244, 224), anchor="ma")
        y += 37
    # bico e gaveta de caixa
    dr.rectangle([382, y, 438, y + 22], fill=(126, 63, 28),
                 outline=(74, 44, 20), width=3)
    dr.rounded_rectangle([225, y + 24, 595, y + 62], 8, fill=(74, 44, 20),
                         outline=(51, 32, 13), width=3)
    dr.text((410, y + 32), f"gaveta: {d['receita']} · conversão "
            f"{d['conversao_pct']}%", font=fonte(15, True),
            fill=(255, 233, 168), anchor="ma")
    dr.text((26, A - 28), "simulação local · 127.0.0.1:6340 · "
            "nada sai da máquina", font=fonte(14), fill=(122, 90, 58))
    return img


def main():
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    cena(0.45).save(os.path.join(RAIZ, "assets", "print.png"))
    quadros = [cena(i / 11) for i in range(12)]
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=140, loop=0)
    print("print.png e demo.gif gerados (820x460, 12 quadros)")


if __name__ == "__main__":
    main()
