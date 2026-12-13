# Año Cristiano em áudio — instruções para o Claude

Projeto de Fernando: o "Año Cristiano" do P. Juan Croisset (trad. Isla, ed. París, Rosa y Bouret, 1864)
lido dia a dia como podcast. Responda ao Fernando em português.

## Como funciona
- `fontes/MM-mes.epub` — EPUB de cada mês (OCR já feito), ex. `01-enero.epub`, `12-diciembre.epub`.
- `fiel/MM-DD.txt` — texto corrigido, ortografia de época, com o latim.
- `textos/MM-DD.txt` — versão para a voz (sem latim, acentuação atual). **É o que vira áudio.**
- O GitHub Actions (`.github/workflows/diario.yml`) roda todo dia ~05:17 de Buenos Aires: pega
  `textos/` do dia, gera o MP3 com a voz es-AR-TomasNeural, sobe no release `episodios` e refaz
  `feed.xml` e `index.html`. Nada disso precisa de ação do Claude.
- O trabalho do Claude é só **preparar os textos** dos dias seguintes.

## Preparar os textos de um dia (repetir para cada dia pedido)
1. `python scripts/extrair_dia.py fontes/MM-mes.epub D > /tmp/raw.txt` (o EPUB do mês do dia) e ler o texto **inteiro**.
2. Corrigir só erros de OCR. **Não modernizar** a ortografia (zelo, á, mas, religion, fué ficam como estão
   no `fiel/`). Erros típicos deste scan:
   - letras trocadas: Je→le, eon→con, cran→eran, Hegó→llegó, Jesueristo→Jesucristo, 4→á, 0→ó, 43→13;
   - palavras coladas (delos, lasanta) ou cortadas por hífen de fim de linha (dis- posiciones);
   - vírgula onde era ponto final antes de maiúscula ("misterio, Es verdad" → "misterio. Es verdad");
   - lixo de página (cabeçalhos, números) e parágrafos partidos no meio da frase por quebra de página;
   - `4.` no começo dos Propósitos = `1.`; `2.` colado no fim do parágrafo anterior → parágrafo novo.
3. **Trechos em duas colunas** (oração, epístola, evangelho, às vezes jaculatórias): o OCR embaralha latim e
   espanhol. Refazer: latim pela Vulgata/Missal (é o texto litúrgico), espanhol juntando os pedaços na ordem.
   Palavra espanhola que sumiu e foi reconstituída pelo latim: marcar `⟦palavra⟧`. Trecho perdido sem como
   reconstituir: `⟦…⟧` e anotar em `revisoes.md`.
4. **Remissões** "y el mismo que el dia II, pág. 35": o OCR lê romanos errado (II→11, IV→1v, XI→x1, VIII→VIH).
   Achar o dia certo pela referência bíblica e copiar o texto (latim + espanhol) para dentro deste dia.
5. Salvar `fiel/MM-DD.txt`: títulos em linhas próprias em MAIÚSCULAS (sem `#`), parágrafos separados por
   linha em branco. Linha 1 = "DIA ...", linha 2 = nome do santo (vira o título do episódio).
6. `python scripts/preparar_fala.py fiel/MM-DD.txt textos/MM-DD.txt -v` (precisa `pip install wordfreq`).
   Conferir a lista de palavras reacentuadas; se alguma estiver errada, acrescentar em MANTER/FORCAR no script.
   Conferir que `textos/` não tem latim nem `⟦`.
7. Em `revisoes.md`, acrescentar uma linha por dia com o que ficou incerto (ou "sem pendências").
8. `git add fiel textos revisoes.md scripts && git commit -m "Textos D1–D2/MM" && git push`.

Referência de qualidade: `fiel/12-13.txt` e `textos/12-13.txt` (Santa Lucía), revisados à mão.

## Virada de mês
Se faltar o EPUB do mês seguinte em `fontes/`, não inventar texto: anotar em `revisoes.md` que é preciso
o Fernando mandar o PDF do volume (o OCR é feito num chat, com a skill livro-para-kindle) e parar.

## Acrescentar o EPUB de um mês novo (feito num chat, a pedido do Fernando)
- Nome: `fontes/MM-mes.epub`, mês em espanhol e minúsculas: 01-enero, 02-febrero, 03-marzo, 04-abril,
  05-mayo, 06-junio, 07-julio, 08-agosto, 09-septiembre, 10-octubre, 11-noviembre, 12-diciembre.
- `scripts/extrair_dia.py` espera um capítulo por dia em `OEBPS/text/diaNN.xhtml` (01–31), com títulos em
  `<h1>/<h2>/<h3>` e texto em `<p>`, como no EPUB de dezembro. Gerar o EPUB nesse formato e testar
  `python scripts/extrair_dia.py fontes/MM-mes.epub 1` antes do commit.
- Commit só do EPUB (`git add fontes/MM-mes.epub`), mensagem "EPUB de <mes>", push para main.
