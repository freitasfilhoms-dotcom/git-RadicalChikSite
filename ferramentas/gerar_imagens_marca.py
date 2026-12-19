"""Gera as imagens de marca do site em assets/marca/ a partir do logotipo oficial:
assets/marca/Logo Glamouroso de Cosméticos Rosa e Dourado.png

Saídas: logo.png (completo, fundo transparente), emblema.png (rosto + flor, para o cabeçalho),
favicon.png (rosto), og.jpg (imagem de compartilhamento).
Uso (a partir de SITE-CLAUDE): python ferramentas/gerar_imagens_marca.py   — requer Pillow.
"""
import os
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARCA = os.path.join(BASE, 'assets', 'marca')
ORIGEM = os.path.join(MARCA, 'Logo Glamouroso de Cosméticos Rosa e Dourado.png')

# recortes no original 1254 x 1254 (x0, y0, x1, y1)
CORTE_LOGO = (95, 20, 1185, 1130)
CORTE_EMBLEMA = (175, 25, 1075, 515)
CORTE_ROSTO = (395, 40, 815, 460)


def transparente(im):
    """Fundo branco vira transparente com borda suave. Só é usado sobre fundos claros."""
    im = im.convert('RGBA')
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, _ = px[x, y]
            claro = min(r, g, b)
            if claro >= 246:
                px[x, y] = (255, 255, 255, 0)
            elif claro > 222:
                px[x, y] = (r, g, b, int(255 * (246 - claro) / 24))
    return im


def reduzir(im, largura):
    return im.resize((largura, round(im.height * largura / im.width)), Image.LANCZOS) if im.width > largura else im


def main():
    base = Image.open(ORIGEM).convert('RGB')
    reduzir(transparente(base.crop(CORTE_LOGO)), 480).save(os.path.join(MARCA, 'logo.png'), optimize=True)
    reduzir(transparente(base.crop(CORTE_EMBLEMA)), 260).save(os.path.join(MARCA, 'emblema.png'), optimize=True)
    rosto = base.crop(CORTE_ROSTO).resize((64, 64), Image.LANCZOS)
    rosto.save(os.path.join(MARCA, 'favicon.png'), optimize=True)
    og = Image.new('RGB', (1200, 630), (255, 255, 255))
    l = reduzir(base.crop(CORTE_LOGO), 10000)
    l.thumbnail((600, 600), Image.LANCZOS)
    og.paste(l, ((1200 - l.width) // 2, (630 - l.height) // 2))
    og.save(os.path.join(MARCA, 'og.jpg'), quality=86, optimize=True)
    for n in ('logo.png', 'emblema.png', 'favicon.png', 'og.jpg'):
        f = os.path.join(MARCA, n)
        print(n, Image.open(f).size, os.path.getsize(f) // 1024, 'KB')


if __name__ == '__main__':
    main()
