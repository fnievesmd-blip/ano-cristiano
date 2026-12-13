"""Junta o OCR página a página de um volume (ocr/MM-mes/pg-NNN.txt) e separa por dia:
fontes/MM/DD.txt, com títulos marcados com '# ' e parágrafos separados por linha em branco.

Uso:  python scripts/montar_mes.py 01-enero
      python scripts/montar_mes.py 12-diciembre --so-paginas   (só fontes/12/paginas.json)
Só reorganiza: não corrige erros de OCR (isso é feito dia a dia, ver CLAUDE.md).
"""
import difflib, glob, json, os, re, sys

NUMS = {'PRIMERO': 1, 'UNO': 1, 'DOS': 2, 'TRES': 3, 'CUATRO': 4, 'CINCO': 5, 'SEIS': 6, 'SIETE': 7,
        'OCHO': 8, 'NUEVE': 9, 'DIEZ': 10, 'ONCE': 11, 'DOCE': 12, 'TRECE': 13, 'CATORCE': 14,
        'QUINCE': 15, 'DIEZ Y SEIS': 16, 'DIEZ Y SIETE': 17, 'DIEZ Y OCHO': 18, 'DIEZ Y NUEVE': 19,
        'VEINTE': 20, 'VEINTE Y UNO': 21, 'VEINTE Y DOS': 22, 'VEINTE Y TRES': 23,
        'VEINTE Y CUATRO': 24, 'VEINTE Y CINCO': 25, 'VEINTE Y SEIS': 26, 'VEINTE Y SIETE': 27,
        'VEINTE Y OCHO': 28, 'VEINTE Y NUEVE': 29, 'TREINTA': 30, 'TREINTA Y UNO': 31}
NUMS.update({'SEGUNDO': 2, 'TERCERO': 3, 'CUARTO': 4, 'QUINTO': 5, 'SEXTO': 6, 'SÉPTIMO': 7,
             'SETIMO': 7, 'SEPTIMO': 7, 'OCTAVO': 8, 'NOVENO': 9, 'DÉCIMO': 10, 'DECIMO': 10})
for k in list(NUMS):  # grafias coladas: DIECISEIS, VEINTIUNO...
    NUMS[k.replace(' Y ', 'I').replace('DIEZI', 'DIECI').replace('VEINTEI', 'VEINTI')] = NUMS[k]
DIA = re.compile(r'^D[IÍ1l]A\s+([A-ZÁÉÍÓÚ ]+?)[\s.,:;"”\'»]*$')
MESES = 'ENERO|FEBRERO|MARZO|ABRIL|MAYO|JUNIO|JULIO|AGOSTO|SETIEMBRE|SEPTIEMBRE|OCTUBRE|NOVIEMBRE|DICIEMBRE'
SECAO = r'^(MARTIROLOGIO|NOTA|REFLEXIONES|MEDITACI|PUNTO|JACULATORIAS|PROP[OÓ]SITOS|LA MISA|ORACION|LA EP[IÍ]STOLA|EL EVANGELIO)'
CABECALHO = re.compile(rf'^(\d+\s*)?(A[ÑN]O CRISTIANO|({MESES})[.,]?\s*D[IÍ1]A\b).*$|^\d{{1,3}}$|^[ivxlcIVXLC\d\s.,]{{1,8}}$')


def numero(t):
    t = re.sub(r'\s+', ' ', t).strip()
    if t in NUMS:
        return NUMS[t]
    perto = difflib.get_close_matches(t, NUMS, n=1, cutoff=0.75)   # PRIMERL -> PRIMERO
    return NUMS[perto[0]] if perto else None


def lixo(p):
    t = p.strip()
    if len(t) <= 3 or re.fullmatch(r'[\d\W_]+', t) or (len(t) < 30 and CABECALHO.match(t)):
        return True
    ws = t.split()   # linha de ornamento: AARACARA AYMARA VVVV...
    return len(ws) >= 5 and t == t.upper() and sum(bool(re.fullmatch(r'[AVYWNMURX]+', w)) for w in ws) / len(ws) > 0.5


def eh_titulo(p):
    letras = re.sub(r'[^A-Za-zÁÉÍÓÚÑÜáéíóúñü]', '', p)
    return 3 <= len(letras) and p == p.upper() and len(p) < 90 and '\n' not in p


ROM = {'I': 1, 'V': 5, 'X': 10, 'L': 50}


def romano(t):
    t = t.upper().replace('Y', 'V').replace('1', 'I').replace('Í', 'I').replace('[', 'I').replace('H', 'II')
    if not re.fullmatch(r'[IVX]+', t):
        return None
    v = 0
    for a, b in zip(t, t[1:] + ' '):
        v += -ROM[a] if b != ' ' and ROM[b] > ROM[a] else ROM[a]
    return v if 1 <= v <= 31 else None


def paginas(mes):
    """Devolve (dia do cabeçalho corrido ou None, texto sem cabeçalho) para cada página."""
    for f in sorted(glob.glob(f'ocr/{mes}/pg-*.txt')):
        linhas = open(f, encoding='utf-8').read().splitlines()
        cab = None
        for l in [x for x in linhas if x.strip()][:2]:
            m = re.search(r'D[IÍ1l]A\s*([IVXYHÍ1\[]{1,7})\b', l.upper())
            if m and len(l.strip()) < 45:
                cab = romano(m[1])
        # tira cabeçalho corrido e número de página do topo e do pé
        while linhas and (not linhas[0].strip() or CABECALHO.match(linhas[0].strip())):
            linhas.pop(0)
        # 1ª linha = cabeçalho corrido (ENERO. DIA I. 33 / AÑO CRISTIANO), mesmo quando o OCR o deturpa
        if linhas and len(linhas[0].strip()) < 45 and not DIA.match(linhas[0].strip().upper()) \
                and (re.search(r'\d', linhas[0]) or linhas[0].strip() == linhas[0].strip().upper()) \
                and not re.match(SECAO, linhas[0].strip().upper()):
            linhas.pop(0)
        while linhas and (not linhas[-1].strip() or re.fullmatch(r'[\d\s]{1,4}', linhas[-1].strip())):
            linhas.pop()
        yield cab, '\n'.join(linhas)


def paragrafos(texto):
    for bloco in re.split(r'\n\s*\n', texto):
        linhas = [l for l in bloco.strip().split('\n') if not lixo(l)]
        if linhas:
            linhas[0] = re.sub(r'^[\s,.;:·•\-—]+', '', linhas[0])
        while len(linhas) > 1 and eh_titulo(linhas[0].strip()):   # títulos colados no texto
            yield linhas.pop(0).strip()
        bloco = '\n'.join(linhas)
        p = re.sub(r'-\n(?=[a-záéíóúñ])', '', bloco.strip())   # hífen de fim de linha
        p = re.sub(r'\s*\n\s*', ' ', p)
        p = re.sub(r'^»\s*', '', p)
        if p and not lixo(p):
            yield p


def montar(mes, so_paginas=False):
    paras, pags, cabs = [], [], {}   # pags[i] = página do parágrafo i; cabs[dia] = 1ª página com esse cabeçalho
    for npg, (cab, pg) in enumerate(paginas(mes)):
        if cab and cab not in cabs:
            cabs[cab] = npg
        ps = list(paragrafos(pg))
        # parágrafo partido pela quebra de página: junta se o anterior não terminou a frase
        if ps and paras and not eh_titulo(paras[-1]) and not eh_titulo(ps[0]) \
                and not re.search(r'[.!?»:;)]$', paras[-1]) and ps[0][:1].islower():
            paras[-1] = paras[-1].rstrip('-') + ('' if paras[-1].endswith('-') else ' ') + ps.pop(0)
        paras += ps
        pags += [npg] * len(ps)

    ndias = {'01': 31, '02': 29, '03': 31, '04': 30, '05': 31, '06': 30, '07': 31, '08': 31,
             '09': 30, '10': 31, '11': 30, '12': 31}[mes[:2]]
    inicio, fim = {}, len(paras)   # inicio[dia] = índice do 1º parágrafo do dia
    atual = None
    for i, p in enumerate(paras):
        if atual and atual >= 27 and re.match(r'^(TABLA|FIN DEL MES)\b', p):
            fim = i
            break
        m = DIA.match(p.strip().upper()) if len(p) < 40 else None
        if m:
            n = numero(m[1])
            if n and (atual is None or atual < n <= atual + 3):
                atual = n
                inicio[n] = i
            elif atual and atual + 1 not in inicio and cabs.get(atual + 1, -9) - 2 <= pags[i] <= cabs.get(atual + 1, -9):
                atual += 1          # "DIA CUARTO" onde devia ser OCTAVO: vale a sequência e o cabeçalho
                inicio[atual] = i

    # dia cujo título "DIA N" o OCR perdeu: acha a página onde o cabeçalho corrido passa a dizer N e,
    # perto dela, o 1º título (nome do santo) que vem depois dos PROPÓSITOS do dia anterior
    reconst = set()
    for n in range(1, ndias + 1):
        if n in inicio or n not in cabs:
            continue
        p0 = cabs[n]
        ant = max([v for d, v in inicio.items() if d < n] or [-1])
        prox = min([v for d, v in inicio.items() if d > n] or [fim])
        cand = [i for i in range(ant + 1, prox) if p0 - 2 <= pags[i] <= p0]
        props = [i for i in cand if re.match(r'^PROP[OÓ]SITOS', paras[i].upper())]
        depois = [i for i in cand if (not props or i > props[-1]) and eh_titulo(paras[i])
                  and not re.match(SECAO, paras[i].upper())]
        if depois:
            inicio[n] = depois[0]
        elif cand:
            inicio[n] = [i for i in cand if pags[i] == p0][0] if any(pags[i] == p0 for i in cand) else cand[0]
        else:
            continue
        reconst.add(n)

    # dia 1 sem título nem cabeçalho: começa depois da folha de rosto ("ROSA Y BOURET")
    if 1 not in inicio:
        fr = [i for i, p in enumerate(paras[:min(inicio.values() or [0])]) if re.search(r'ROSA Y BOURET', p)]
        if fr:
            inicio[1] = fr[-1] + 1
            reconst.add(1)

    num = mes.split('-')[0]
    os.makedirs(f'fontes/{num}', exist_ok=True)
    ordem = sorted(inicio, key=lambda d: inicio[d])
    # páginas do PDF de cada dia (para a tela de revisão)
    reais = [int(re.search(r'(\d+)', os.path.basename(f))[1]) for f in sorted(glob.glob(f'ocr/{mes}/pg-*.txt'))]
    mapa = {}
    for k, n in enumerate(ordem):
        a, b = inicio[n], (inicio[ordem[k + 1]] if k + 1 < len(ordem) else fim)
        if b > a:
            mapa[str(n)] = [reais[pags[a]], reais[pags[b - 1]]]
    json.dump(mapa, open(f'fontes/{num}/paginas.json', 'w'), indent=0)
    if so_paginas:
        print(f'{mes}: páginas de {len(mapa)} dias'); return
    for k, n in enumerate(ordem):
        a, b = inicio[n], (inicio[ordem[k + 1]] if k + 1 < len(ordem) else fim)
        ps = [('# ' if eh_titulo(p) else '') + p for p in paras[a:b]]
        if n in reconst:
            ps.insert(0, f'# DIA {n} (o OCR perdeu este título: conferir onde o dia começa)')
        open(f'fontes/{num}/{n:02d}.txt', 'w', encoding='utf-8').write('\n\n'.join(ps) + '\n')
    faltam = [d for d in range(1, ndias + 1) if d not in inicio]
    print(f'{mes}: {len(inicio)} dias' + (f'; reconstituídos {sorted(reconst)}' if reconst else '')
          + (f'; faltam {faltam}' if faltam else ''))


if __name__ == '__main__':
    so = '--so-paginas' in sys.argv     # mês que já tem texto melhor (ex.: dezembro, do EPUB)
    for mes in [a for a in sys.argv[1:] if not a.startswith('--')]:
        montar(mes, so)
