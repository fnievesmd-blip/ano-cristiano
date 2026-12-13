# Texto bruto por dia (OCR automático)

Gerado por `scripts/montar_mes.py` a partir de `ocr/`. A divisão por dia é automática: conferir
sempre se o dia começa e termina no lugar certo ao preparar o texto (ver CLAUDE.md).

Dias cujo título "DIA ..." o OCR perdeu (começo do dia reconstituído — conferir com atenção):

- 01/28
- 02/28
- 04/05
- 04/28
- 05/22
- 05/26
- 07/22
- 08/01
- 09/01

Dias com tamanho fora do normal (podem ter texto do dia vizinho, ou faltar texto):

- 06/09: 478 palavras
- 03/18: 15334 palavras
- 07/05: 15983 palavras
- 10/25: 16227 palavras
- 05/13: 16764 palavras
- 05/05: 17049 palavras
- 04/27: 17227 palavras
- 01/28: 20183 palavras

Fevereiro: o volume não tem dia 29 (só importa em ano bissexto).
