"""Gera o MP3 de um dia do Año Cristiano a partir do texto preparado para a fala.

Uso (Windows, no Prompt de Comando, dentro da pasta dos scripts):
    python gerar_audio.py "13 de diciembre - Santa Lucía (para ouvir).txt"
    python gerar_audio.py texto.txt --voz es-ES-AlvaroNeural
    python gerar_audio.py texto.txt --motor piper --modelo es_ES-davefx-medium.onnx

Motores:
  edge   (padrão) vozes neurais da Microsoft, grátis, precisa de internet.  pip install edge-tts
         vozes boas em espanhol: es-AR-TomasNeural (padrão), es-ES-AlvaroNeural, es-ES-ElviraNeural (mulher),
         es-AR-TomasNeural, es-MX-JorgeNeural.  Para ver todas: edge-tts --list-voices
  piper  100% local, roda em CPU, sem internet.  pip install piper-tts  + baixar o modelo
         (.onnx e .onnx.json) em huggingface.co/rhasspy/piper-voices (pasta es/es_ES).
         Precisa do ffmpeg para converter o WAV em MP3.
"""
import argparse, asyncio, os, re, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument('texto')
ap.add_argument('--motor', choices=['edge', 'piper'], default='edge')
ap.add_argument('--voz', default='es-AR-TomasNeural')
ap.add_argument('--velocidade', default='-5%', help='edge: ritmo da fala, ex. -10%% ou +0%%')
ap.add_argument('--modelo', help='piper: caminho do .onnx')
ap.add_argument('--saida', help='nome do MP3 (padrão: mesmo nome do texto)')
a = ap.parse_args()

texto = open(a.texto, encoding='utf-8').read()
m = re.search(r'(\d+) de (\w+)', os.path.basename(a.texto))
abertura = 'Año Cristiano, del padre Juan Croisset.'
if m:
    abertura += f' {m[1]} de {m[2]}.'
texto = abertura + '\n\n' + texto
saida = a.saida or re.sub(r'\s*\(para ouvir\)', '', os.path.splitext(a.texto)[0]) + '.mp3'

if a.motor == 'edge':
    import edge_tts
    async def falar():
        await edge_tts.Communicate(texto, a.voz, rate=a.velocidade).save(saida)
    asyncio.run(falar())
else:
    if not a.modelo:
        sys.exit('Com --motor piper, informe --modelo caminho/do/modelo.onnx')
    wav = saida[:-4] + '.wav'
    subprocess.run([sys.executable, '-m', 'piper', '--model', a.modelo, '--output_file', wav,
                    '--sentence_silence', '0.35'], input=texto.encode('utf-8'), check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-b:a', '64k', saida], check=True)
    os.remove(wav)

print('Pronto:', saida)
