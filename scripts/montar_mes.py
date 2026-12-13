"""Junta o OCR página a página de um volume (ocr/MM-mes/pg-NNN.txt) e separa por dia:
fontes/MM/DD.txt, com títulos marcados com '# ' e parágrafos separados por linha em branco.

Uso:  python scripts/montar_mes.py 01-enero
Só reorganiza: não corrige erros de OCR (isso é feito dia a dia, ver CLAUDE.md).
"""
import glob, os, re, sys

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
DIA = re.compile(r'^D[IÍ1l]A\s+([A-ZÁÉÍÓÚ ]+?)\s*[.,:]?$')
MESES = 'ENERO|FEBRERO|MARZO|ABRIL|MAYO|JUNIO|JULIO|AGOSTO|SETIEMBRE|SEPTIEMBRE|OCTUBRE|NOVIEMBRE|DICIEMBRE'
CABECALHO = re.compile(rf'^(\d+\s*)?(A[ÑN]O CRISTIANO|({MESES})[.,]?\s*D[IÍ1]A\b).*$|^\d{{1,3}}$|^[ivxlcIVXLC\d\s.,]{{1,8}}$')


def lixo(p):
    t = p.strip()
    if len(t) <= 3 or re.fullmatch(r'[\d\W_]+', t) or (len(t) < 30 and CABECALHO.match(t)):
        return True
    ws = t.split()   # linha de ornamento: AARACARA AYMARA VVVV...
    return len(ws) >= 5 and t == t.upper() and sum(bool(re.fullmatch(r'[AVYWNMURX]+', w)) for w in ws) / len(ws) > 0.5


def eh_titulo(p):
    letras = re.sub(r'[^A-Za-zÁÉÍÓÚÑÜáéíóúñü]', '', p)
    return 3 <= len(letras) and p == p.upper() and len(p) < 90 and '\n' not in p


def paginas(mes):
    for f in sorted(glob.glob(f'ocr/{mes}/pg-*.txt')):
        linhas = open(f, encoding='utf-8').read().splitlines()
        # tira cabeçalho corrido e número de página do topo e do pé
        while linhas and (not linhas[0].strip() or CABECALHO.match(linhas[0].strip())):
            linhas.pop(0)
        # 1ª linha = cabeçalho corrido (ENERO. DIA I. 33 / AÑO CRISTIANO), mesmo quando o OCR o deturpa
        if linhas and len(linhas[0].strip()) < 45 and not DIA.match(linhas[0].strip().upper()) \
                and (re.search(r'\d', linhas[0]) or linhas[0].strip() == linhas[0].strip().upper()) \
                and not re.match(r'^(MARTIROLOGIO|NOTA|REFLEXIONES|MEDITACI|PUNTO|JACULATORIAS|PROP[OÓ]SITOS|LA MISA|ORACION)', linhas[0].strip().upper()):
            linhas.pop(0)
        while linhas and (not linhas[-1].strip() or re.fullmatch(r'[\d\s]{1,4}', linhas[-1].strip())):
            linhas.pop()
        yield '\n'.join(linhas)


def paragrafos(texto):
    for bloco in re.split(r'\n\s*\n', texto):
        linhas = bloco.strip().split('\n')
        while len(linhas) > 1 and eh_titulo(linhas[0].strip()):   # títulos colados no texto
            yield linhas.pop(0).strip()
        bloco = '\n'.join(linhas)
        p = re.sub(r'-\n(?=[a-záéíóúñ])', '', bloco.strip())   # hífen de fim de linha
        p = re.sub(r'\s*\n\s*', ' ', p)
        p = re.sub(r'^»\s*', '', p)
        if p and not lixo(p):
            yield p


def montar(mes):
    paras = []
    for pg in paginas(mes):
        ps = list(paragrafos(pg))
        # parágrafo partido pela quebra de página: junta se o anterior não terminou a frase
        if ps and paras and not eh_titulo(paras[-1]) and not eh_titulo(ps[0]) \
                and not re.search(r'[.!?»:;)]$', paras[-1]) and ps[0][:1].islower():
            paras[-1] = paras[-1].rstrip('-') + ('' if paras[-1].endswith('-') else ' ') + ps.pop(0)
        paras += ps

    dias, atual = {}, None
    for p in paras:
        m = DIA.match(p.strip().upper()) if len(p) < 40 else None
        if m:
            n = NUMS.get(re.sub(r'\s+', ' ', m[1]).strip())
            if n and (atual is None or n == atual + 1):
                atual = n
                dias[n] = []
        if atual is None:
            continue
        if re.match(r'^TABLA\b', p) and atual >= 28:
            break
        dias[atual].append(('# ' if eh_titulo(p) else '') + p)

    num = mes.split('-')[0]
    os.makedirs(f'fontes/{num}', exist_ok=True)
    for n, ps in dias.items():
        open(f'fontes/{num}/{n:02d}.txt', 'w', encoding='utf-8').write('\n\n'.join(ps) + '\n')
    faltam = [d for d in range(1, max(dias or [0]) + 1) if d not in dias]
    print(f'{mes}: {len(dias)} dias' + (f'; faltam {faltam}' if faltam else ''))


if __name__ == '__main__':
    for mes in sys.argv[1:]:
        montar(mes)
