"""Extrai o texto de um dia do EPUB do Año Cristiano (o que foi feito para o Kindle).
Uso:  python scripts/extrair_dia.py fontes/12-diciembre.epub 13 > /tmp/dia13.txt
Títulos saem com '# ' na frente; parágrafos separados por linha em branco.
"""
import html, re, sys, zipfile
epub, dia = sys.argv[1], int(sys.argv[2])
s = zipfile.ZipFile(epub).read(f'OEBPS/text/dia{dia:02d}.xhtml').decode('utf-8')
blocos = []
for m in re.finditer(r'<(h\d|p)[^>]*>(.*?)</\1>', s, re.S):
    t = html.unescape(re.sub(r'<[^>]+>', '', m.group(2))).strip()
    blocos.append(('# ' if m.group(1) != 'p' else '') + t)
sys.stdout.reconfigure(encoding='utf-8')
print('\n\n'.join(blocos))
