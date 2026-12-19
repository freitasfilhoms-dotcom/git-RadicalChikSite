"""Atualiza a base de produtos do site e gera catalogo_radical.js.

Fluxo:
  1. Lê a lista mestra produtos/produtos.csv.
  2. Aplica, em ordem de data do arquivo, cada .csv deixado em produtos/atualizacoes/:
       a) relatório do sistema "PRODUTOS COM PREÇO ALTERADOS" (MS Pantanal), ou
       b) planilha manual com cabeçalho contendo CODIGO e PRECO_VENDA (demais colunas opcionais).
     Código existente -> substitui o preço (e demais campos informados na planilha).
     Código novo      -> inclui; fica ATIVO=NAO se faltar descrição, preço ou grupo.
  3. Barra erros (preço inválido, código repetido, variação acima do limite sem confirmação).
  4. Grava histórico, pendências e gera o catálogo do site (só produtos ATIVO=SIM e completos).

Uso (a partir de SITE-CLAUDE, ou pelo ATUALIZAR_SITE.bat):
    python ferramentas/atualizar_catalogo.py            aplica e grava
    python ferramentas/atualizar_catalogo.py --simular  só mostra o que faria, não grava nada
    python ferramentas/atualizar_catalogo.py --entrada PASTA   lê atualizações de outra pasta
"""
import csv
import glob
import io
import json
import os
import re
import shutil
import sys
import unicodedata
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROD = os.path.join(BASE, 'produtos')
MESTRA = os.path.join(PROD, 'produtos.csv')
ATU = os.path.join(PROD, 'atualizacoes')
HIST = os.path.join(PROD, 'historico')
PEND = os.path.join(PROD, 'PENDENCIAS.csv')
ASSETS = os.path.join(BASE, 'assets')
INDICE = os.path.join(ASSETS, '_indice_imagens.csv')
SAIDA = os.path.join(BASE, 'catalogo_radical.js')

COLS = ['CODIGO', 'DESCRICAO', 'PRECO_VENDA', 'GRUPO', 'SUBCATEGORIA', 'IMAGEM', 'FOTO', 'ULTIMAS_UNIDADES', 'ATIVO', 'DESTAQUE']
GRUPOS = ['Cabelo', 'Unhas', 'Maquiagem', 'Acessórios', 'Pele e corpo', 'Perfumaria e higiene', 'Outros']
LIMITE_VARIACAO = 0.50  # 50 %: acima disso o preço só muda com CONFIRMAR=SIM na planilha manual
AGORA = datetime.now()


# ---------------------------------------------------------------- utilitários
def sem_acento(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s or '') if unicodedata.category(c) != 'Mn')


def chave(s):
    """Normaliza nome de coluna: 'Preço de venda' -> 'PRECO_DE_VENDA'."""
    return re.sub(r'[^A-Z0-9]+', '_', sem_acento(s).upper()).strip('_')


def ler_texto(caminho):
    dados = open(caminho, 'rb').read()
    for cod in ('utf-8-sig', 'cp1252'):
        try:
            return dados.decode(cod)
        except UnicodeDecodeError:
            pass
    return dados.decode('latin-1')


def codigo(x):
    x = (x or '').strip().strip('"').strip()
    x = re.sub(r'\.0+$', '', x)          # Excel: 934.0
    if x.isdigit():
        return x.zfill(6)               # Excel tira zeros à esquerda: 934 -> 000934
    return x.upper()


def preco(x):
    s = (x or '').upper().replace('R$', '').replace('\xa0', '').replace(' ', '').strip()
    if not s:
        return None
    if ',' in s:
        s = s.replace('.', '').replace(',', '.')
    elif re.fullmatch(r'\d{1,3}(\.\d{3})+', s):
        s = s.replace('.', '')
    try:
        return round(float(s), 2)
    except ValueError:
        return None


def fmt(v):
    return '' if v is None else f'{v:.2f}'.replace('.', ',')


def simnao(x, padrao=''):
    x = chave(x)
    if x in ('SIM', 'S', '1', 'X', 'TRUE', 'VERDADEIRO'):
        return 'SIM'
    if x in ('NAO', 'N', '0', 'FALSE', 'FALSO'):
        return 'NAO'
    return padrao


def grupo_valido(g):
    g2 = chave(g)
    for G in GRUPOS:
        if chave(G) == g2:
            return G
    return None


def ler_csv(texto):
    return [r for r in csv.reader(io.StringIO(texto), delimiter=';')]


# ---------------------------------------------------------------- índice de imagens
def carregar_indice():
    if not os.path.exists(INDICE):
        return {}
    linhas = ler_csv(ler_texto(INDICE))
    cab = [chave(c) for c in linhas[0]]
    out = {}
    for r in linhas[1:]:
        d = dict(zip(cab, r))
        if not d.get('CODIGO'):
            continue
        pasta = d.get('PASTA', 'imagens')
        rel = d['ARQUIVO'] if pasta == 'imagens' else pasta + '/' + d['ARQUIVO']
        ader = preco(d.get('ADERENCIA', '')) or 0
        out[codigo(d['CODIGO'])] = (rel, 'CONFERIDA' if ader >= 1 and pasta == 'imagens' else 'APROXIMADA')
    return out


# ---------------------------------------------------------------- mestra
def carregar_mestra():
    if not os.path.exists(MESTRA):
        sys.exit(f'ERRO: lista mestra não encontrada: {MESTRA}')
    linhas = ler_csv(ler_texto(MESTRA))
    cab = [chave(c) for c in linhas[0]]
    faltam = [c for c in ('CODIGO', 'DESCRICAO', 'PRECO_VENDA') if c not in cab]
    if faltam:
        sys.exit(f'ERRO: produtos.csv sem as colunas {faltam}')
    mestra, ordem, dup = {}, [], []
    for n, r in enumerate(linhas[1:], start=2):
        if not any(x.strip() for x in r):
            continue
        d = {c: '' for c in COLS}
        d.update({k: (v or '').strip() for k, v in zip(cab, r) if k in COLS})
        d['CODIGO'] = codigo(d['CODIGO'])
        if d['CODIGO'] in mestra:
            dup.append(f"{d['CODIGO']} (linha {n})")
            continue
        mestra[d['CODIGO']] = d
        ordem.append(d['CODIGO'])
    if dup:
        sys.exit('ERRO: código repetido em produtos.csv — corrija antes de continuar:\n  ' + '\n  '.join(dup))
    return mestra, ordem


def gravar_mestra(mestra, ordem):
    with open(MESTRA, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';', lineterminator='\r\n')
        w.writerow(COLS)
        for c in ordem:
            w.writerow([mestra[c].get(k, '') for k in COLS])


# ---------------------------------------------------------------- leitura das atualizações
RE_SISTEMA = re.compile(r'^\d+;(\d\d)/(\d\d)/(\d{4});(\d{3,});')


def ler_atualizacao(caminho):
    """Devolve (tipo, registros). Cada registro: dict com chaves de COLS + CONFIRMAR."""
    texto = ler_texto(caminho)
    linhas = texto.splitlines()
    if sum(1 for l in linhas if RE_SISTEMA.match(l)) > 0:
        ult = {}
        for i, l in enumerate(linhas):
            m = RE_SISTEMA.match(l)
            if not m:
                continue
            f = l.split(';')
            if len(f) < 7:
                continue
            k = (m.group(3) + m.group(2) + m.group(1), i)  # data AAAAMMDD, depois ordem da linha
            c = codigo(f[2])
            reg = {'CODIGO': c, 'DESCRICAO': re.sub(r'\s+', ' ', ' '.join(f[3:-3])).strip(), 'PRECO_VENDA': f[-1],
                   '_data': f'{m.group(1)}/{m.group(2)}/{m.group(3)}'}
            if c not in ult or k >= ult[c][0]:
                ult[c] = (k, reg)
        return 'relatório do sistema', [v[1] for v in ult.values()]
    linhas = ler_csv(texto)
    if not linhas:
        return None, []
    cab = [chave(c) for c in linhas[0]]
    apelidos = {'PRECO': 'PRECO_VENDA', 'PRECO_DE_VENDA': 'PRECO_VENDA', 'VALOR': 'PRECO_VENDA', 'V_ATUAL': 'PRECO_VENDA',
                'COD': 'CODIGO', 'CODIGO_PRODUTO': 'CODIGO', 'PRODUTO': 'DESCRICAO', 'NOME': 'DESCRICAO',
                'SUBGRUPO': 'SUBCATEGORIA', 'ULTIMAS': 'ULTIMAS_UNIDADES'}
    cab = [apelidos.get(c, c) for c in cab]
    if 'CODIGO' not in cab:
        return None, []
    regs = []
    for r in linhas[1:]:
        if not any(x.strip() for x in r):
            continue
        d = {k: (v or '').strip() for k, v in zip(cab, r)}
        d['CODIGO'] = codigo(d.get('CODIGO', ''))
        regs.append(d)
    return 'planilha manual', regs


# ---------------------------------------------------------------- aplicação
def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    simular = '--simular' in sys.argv
    entrada = ATU
    if '--entrada' in sys.argv:
        entrada = os.path.abspath(sys.argv[sys.argv.index('--entrada') + 1])

    mestra, ordem = carregar_mestra()
    indice = carregar_indice()
    alteracoes, pend = [], []
    incluidos = set()
    resumo = {'precos': 0, 'inclusoes': 0, 'outros': 0, 'barrados': 0}
    processados = []

    def log(arq, c, campo, antes, depois):
        alteracoes.append([AGORA.strftime('%d/%m/%Y %H:%M'), arq, c, mestra[c]['DESCRICAO'], campo, antes, depois])

    arquivos = sorted(glob.glob(os.path.join(entrada, '*.csv')), key=os.path.getmtime)
    if not arquivos:
        print(f'Nenhum arquivo .csv em {entrada} — só vou regenerar o catálogo.')

    for caminho in arquivos:
        arq = os.path.basename(caminho)
        tipo, regs = ler_atualizacao(caminho)
        if not tipo:
            print(f'[IGNORADO] {arq}: formato não reconhecido (precisa ser o relatório de preço alterado '
                  f'do sistema ou ter coluna CODIGO). O arquivo ficou na pasta.')
            pend.append(['ARQUIVO NAO RECONHECIDO', '', '', 'formato desconhecido', arq])
            continue
        print(f'[{tipo}] {arq}: {len(regs)} registro(s)')
        processados.append(caminho)
        for r in regs:
            c = r.get('CODIGO', '')
            if not c:
                pend.append(['LINHA SEM CODIGO', '', r.get('DESCRICAO', ''), '', arq]); resumo['barrados'] += 1
                continue
            novo_p = preco(r.get('PRECO_VENDA', '')) if r.get('PRECO_VENDA', '').strip() else None
            if r.get('PRECO_VENDA', '').strip() and (novo_p is None or novo_p <= 0):
                pend.append(['PRECO INVALIDO', c, r.get('DESCRICAO', ''), f"valor lido: '{r.get('PRECO_VENDA')}'", arq])
                resumo['barrados'] += 1
                continue
            confirmar = simnao(r.get('CONFIRMAR', '')) == 'SIM'

            if c in mestra:
                d = mestra[c]
                if novo_p is not None:
                    antigo = preco(d['PRECO_VENDA'])
                    if antigo and abs(novo_p - antigo) / antigo > LIMITE_VARIACAO and not confirmar:
                        pend.append(['VARIACAO ACIMA DO LIMITE', c, d['DESCRICAO'],
                                     f'{fmt(antigo)} -> {fmt(novo_p)} ({(novo_p / antigo - 1) * 100:+.0f}%). '
                                     f'Para aplicar: planilha manual com CONFIRMAR=SIM', arq])
                        resumo['barrados'] += 1
                    elif antigo != novo_p:
                        log(arq, c, 'PRECO_VENDA', fmt(antigo), fmt(novo_p))
                        d['PRECO_VENDA'] = fmt(novo_p); resumo['precos'] += 1
                if tipo == 'planilha manual':
                    for campo in ('DESCRICAO', 'GRUPO', 'SUBCATEGORIA', 'IMAGEM', 'FOTO', 'ULTIMAS_UNIDADES', 'ATIVO', 'DESTAQUE'):
                        v = r.get(campo, '').strip()
                        if not v:
                            continue
                        if campo in ('ULTIMAS_UNIDADES', 'ATIVO', 'DESTAQUE'):
                            v = simnao(v, d[campo])
                        if campo == 'GRUPO':
                            v = grupo_valido(v) or v
                        if v != d[campo]:
                            log(arq, c, campo, d[campo], v); d[campo] = v; resumo['outros'] += 1
            else:
                img, foto = indice.get(c, ('', 'APROXIMADA'))
                d = {k: '' for k in COLS}
                d.update({'CODIGO': c, 'DESCRICAO': r.get('DESCRICAO', '').strip(),
                          'PRECO_VENDA': fmt(novo_p), 'GRUPO': grupo_valido(r.get('GRUPO', '')) or r.get('GRUPO', '').strip(),
                          'SUBCATEGORIA': r.get('SUBCATEGORIA', '').strip(),
                          'IMAGEM': r.get('IMAGEM', '').strip() or img,
                          'FOTO': r.get('FOTO', '').strip().upper() or foto,
                          'ULTIMAS_UNIDADES': simnao(r.get('ULTIMAS_UNIDADES', ''), 'NAO'),
                          'DESTAQUE': simnao(r.get('DESTAQUE', ''), 'NAO')})
                completo = d['DESCRICAO'] and novo_p and grupo_valido(d['GRUPO'])
                pedido = simnao(r.get('ATIVO', ''), '')
                d['ATIVO'] = 'SIM' if (completo and pedido != 'NAO' and tipo == 'planilha manual') else 'NAO'
                mestra[c] = d; ordem.append(c); incluidos.add(c)
                log(arq, c, 'INCLUSAO', '', f"preço {d['PRECO_VENDA']} | ativo {d['ATIVO']}")
                resumo['inclusoes'] += 1

    # ------------------------------------------------ validação e geração
    cat, fora = [], 0
    for c in ordem:
        d = mestra[c]
        if simnao(d['ATIVO'], 'NAO') != 'SIM':
            if c in incluidos and not grupo_valido(d['GRUPO']):
                pend.append(['NOVO INATIVO - FALTA GRUPO', c, d['DESCRICAO'],
                             'preencha GRUPO (' + ', '.join(GRUPOS) + ') e ATIVO=SIM', ''])
            continue
        p = preco(d['PRECO_VENDA']); g = grupo_valido(d['GRUPO'])
        motivo = ('sem descrição' if not d['DESCRICAO'] else 'preço inválido' if not p or p <= 0
                  else f"grupo '{d['GRUPO']}' não existe" if not g else '')
        if motivo:
            pend.append(['FORA DO SITE', c, d['DESCRICAO'], motivo, '']); fora += 1
            continue
        img = d['IMAGEM']
        if img and not os.path.exists(os.path.join(ASSETS, img)):
            pend.append(['FOTO NAO ENCONTRADA', c, d['DESCRICAO'], f'assets/{img}', '']); img = ''
        item = {'c': c, 'n': d['DESCRICAO'], 'p': p, 'g': g, 's': d['SUBCATEGORIA'] or 'Diversos', 'i': img}
        if d['FOTO'].upper() != 'CONFERIDA' or not img:
            item['f'] = 1
        if simnao(d['ULTIMAS_UNIDADES'], 'NAO') == 'SIM':
            item['u'] = 1
        if simnao(d.get('DESTAQUE', ''), 'NAO') == 'SIM':
            item['d'] = 1
        cat.append(item)

    print('-' * 70)
    print(f"Preços alterados: {resumo['precos']} | Inclusões: {resumo['inclusoes']} | "
          f"Outros campos: {resumo['outros']} | Barrados: {resumo['barrados']}")
    print(f'Produtos no site: {len(cat)} | Fora do site por erro: {fora} | Pendências: {len(pend)}')
    tipos = {}
    for p in pend:
        tipos[p[0]] = tipos.get(p[0], 0) + 1
    for t, n in sorted(tipos.items()):
        print(f'   {t}: {n}')

    if simular:
        print('\nSIMULAÇÃO — nada foi gravado.')
        for a in alteracoes[:15]:
            print('   ', ' | '.join(str(x) for x in a[2:]))
        if len(alteracoes) > 15:
            print(f'    ... e mais {len(alteracoes) - 15}')
        return

    os.makedirs(os.path.join(HIST, 'backup'), exist_ok=True)
    carimbo = AGORA.strftime('%Y-%m-%d_%H%M%S')
    if alteracoes:
        shutil.copy2(MESTRA, os.path.join(HIST, 'backup', f'produtos_{carimbo}.csv'))
        gravar_mestra(mestra, ordem)
        hist = os.path.join(HIST, 'alteracoes.csv')
        novo = not os.path.exists(hist)
        with open(hist, 'a', encoding='utf-8-sig' if novo else 'utf-8', newline='') as f:
            w = csv.writer(f, delimiter=';', lineterminator='\r\n')
            if novo:
                w.writerow(['PROCESSADO_EM', 'ARQUIVO', 'CODIGO', 'DESCRICAO', 'CAMPO', 'ANTES', 'DEPOIS'])
            w.writerows(alteracoes)
    with open(PEND, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter=';', lineterminator='\r\n')
        w.writerow(['TIPO', 'CODIGO', 'DESCRICAO', 'DETALHE', 'ARQUIVO'])
        w.writerows(pend)
    if entrada == ATU:
        dest = os.path.join(ATU, 'processados')
        os.makedirs(dest, exist_ok=True)
        for caminho in processados:
            shutil.move(caminho, os.path.join(dest, f'{carimbo}_{os.path.basename(caminho)}'))
    js = ('/* Catálogo Radical Chik — GERADO por ferramentas/atualizar_catalogo.py a partir de produtos/produtos.csv.\n'
          '   Não edite à mão. Campos: c=código, n=nome, p=preço de venda (R$), g=grupo, s=subcategoria,\n'
          '   i=imagem relativa a assets/, f=1 foto aproximada, u=1 últimas unidades, d=1 destaque (mais procurados).\n'
          f'   Gerado em {AGORA.strftime("%d/%m/%Y %H:%M")}. */\n'
          'window.CATALOGO=' + json.dumps(cat, ensure_ascii=False, separators=(',', ':')) + ';\n')
    open(SAIDA, 'w', encoding='utf-8').write(js)
    print(f'\nGravado: catalogo_radical.js ({len(cat)} produtos), produtos/PENDENCIAS.csv'
          + (', produtos/produtos.csv (backup em produtos/historico/backup)' if alteracoes else ''))


if __name__ == '__main__':
    main()
