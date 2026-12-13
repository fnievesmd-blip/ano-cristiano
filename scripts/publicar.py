"""Publica o episódio do dia: gera o MP3 (voz es-AR-TomasNeural), sobe para o release
"episodios" do GitHub e refaz feed.xml e index.html.

Roda sozinho todo dia pelo GitHub Actions (.github/workflows/diario.yml).
Uso manual:  python scripts/publicar.py            -> hoje (horário de Buenos Aires)
             python scripts/publicar.py 2026-12-13 -> um dia específico
Publica também, dos últimos 7 dias, os que tinham texto pronto mas ficaram sem episódio.
"""
import asyncio, datetime as dt, html, json, os, subprocess, sys
from email.utils import format_datetime
from zoneinfo import ZoneInfo

REPO = os.environ.get('GITHUB_REPOSITORY', 'fnievesmd-blip/ano-cristiano')
DONO, NOME = REPO.split('/')
SITE = f'https://{DONO}.github.io/{NOME}'
TAG = 'episodios'
VOZ = 'es-AR-TomasNeural'
TZ = ZoneInfo('America/Argentina/Buenos_Aires')
MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
         'septiembre', 'octubre', 'noviembre', 'diciembre']
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EPS = os.path.join(RAIZ, 'episodios.json')


def sh(*args, check=True):
    return subprocess.run(args, check=check, capture_output=True, text=True)


def titulo_do_texto(texto):
    linhas = [l.strip() for l in texto.split('\n\n') if l.strip()]
    return linhas[1].rstrip('.') if len(linhas) > 1 else ''


def publicar_dia(data, eps):
    chave = data.isoformat()
    if any(e['data'] == chave for e in eps):
        print(chave, 'já publicado'); return False
    arq = os.path.join(RAIZ, 'textos', f'{data.month:02d}-{data.day:02d}.txt')
    if not os.path.exists(arq):
        print(chave, 'sem texto pronto em', os.path.relpath(arq, RAIZ)); return False
    texto = open(arq, encoding='utf-8').read()
    santo = titulo_do_texto(texto)
    fala = f'Año Cristiano, del padre Juan Croisset. {data.day} de {MESES[data.month - 1]}.\n\n' + texto

    import edge_tts
    mp3 = f'/tmp/{chave}.mp3'
    asyncio.run(edge_tts.Communicate(fala, VOZ, rate='-5%').save(mp3))

    from mutagen.mp3 import MP3
    dur = int(MP3(mp3).info.length)
    if sh('gh', 'release', 'view', TAG, check=False).returncode != 0:
        sh('gh', 'release', 'create', TAG, '--title', 'Episódios',
           '--notes', 'Arquivos de áudio do podcast. O feed é ' + SITE + '/feed.xml')
    sh('gh', 'release', 'upload', TAG, mp3, '--clobber')
    eps.append({'data': chave,
                'titulo': f'{data.day} de {MESES[data.month - 1]} — {santo}',
                'url': f'https://github.com/{REPO}/releases/download/{TAG}/{chave}.mp3',
                'bytes': os.path.getsize(mp3), 'duracao': dur})
    print(chave, 'publicado:', santo, f'({dur // 60} min)')
    return True


def escrever_feed(eps):
    eps = sorted(eps, key=lambda e: e['data'], reverse=True)
    itens = []
    for e in eps:
        d = dt.date.fromisoformat(e['data'])
        quando = dt.datetime(d.year, d.month, d.day, 5, 0, tzinfo=TZ)
        h, m, s = e['duracao'] // 3600, e['duracao'] % 3600 // 60, e['duracao'] % 60
        itens.append(f'''    <item>
      <title>{html.escape(e['titulo'])}</title>
      <description>Año Cristiano del P. Juan Croisset: vida del santo, epístola y evangelio del día, meditación, jaculatorias y propósitos.</description>
      <enclosure url="{e['url']}" length="{e['bytes']}" type="audio/mpeg"/>
      <guid isPermaLink="false">{e['data']}</guid>
      <pubDate>{format_datetime(quando)}</pubDate>
      <itunes:duration>{h:02d}:{m:02d}:{s:02d}</itunes:duration>
    </item>''')
    feed = f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>Año Cristiano — P. Juan Croisset</title>
    <link>{SITE}/</link>
    <atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>
    <language>es</language>
    <description>El Año Cristiano del P. Juan Croisset (trad. del P. José Francisco de Isla, ed. París 1864), leído día a día: la vida del santo, la misa, la meditación y los propósitos.</description>
    <itunes:author>P. Juan Croisset</itunes:author>
    <itunes:image href="{SITE}/capa.png"/>
    <itunes:category text="Religion &amp; Spirituality"><itunes:category text="Christianity"/></itunes:category>
    <itunes:explicit>false</itunes:explicit>
{chr(10).join(itens)}
  </channel>
</rss>
'''
    open(os.path.join(RAIZ, 'feed.xml'), 'w', encoding='utf-8').write(feed)

    linhas = ''.join(f'<li><b>{html.escape(e["titulo"])}</b><br><audio controls preload="none" src="{e["url"]}"></audio></li>' for e in eps)
    pagina = f'''<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Año Cristiano — P. Juan Croisset</title>
<style>body{{font-family:Georgia,serif;max-width:640px;margin:2rem auto;padding:0 1rem;color:#222;background:#fbf8f1}}
h1{{font-weight:normal}}li{{margin:1.2rem 0;list-style:none}}audio{{width:100%;margin-top:.4rem}}code{{background:#eee;padding:2px 4px}}</style></head>
<body><img src="capa.png" alt="" width="120"><h1>Año Cristiano</h1><p>P. Juan Croisset — un episodio por día.</p>
<p>Para suscribirse en una app de podcasts, añada este feed: <code>{SITE}/feed.xml</code></p><ul>{linhas}</ul></body></html>
'''
    open(os.path.join(RAIZ, 'index.html'), 'w', encoding='utf-8').write(pagina)


if __name__ == '__main__':
    eps = json.load(open(EPS, encoding='utf-8')) if os.path.exists(EPS) else []
    hoje = dt.datetime.now(TZ).date()
    if len(sys.argv) > 1 and sys.argv[1].strip():
        dias = [dt.date.fromisoformat(sys.argv[1].strip())]
    else:
        dias = [hoje - dt.timedelta(days=k) for k in range(6, -1, -1)]
    for d in dias:
        publicar_dia(d, eps)
    json.dump(eps, open(EPS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    escrever_feed(eps)
