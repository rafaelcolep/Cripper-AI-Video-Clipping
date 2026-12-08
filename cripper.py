import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOOKS = re.compile(r'\b(nunca|sempre|porque|por que|como|segredo|verdade|erro|melhor|pior|imagina|sabia|incr[ií]vel|why|how|never|secret|mistake|best|worst)\b', re.I)


def candidates(segments, count, target, minimum=12, rank_model=None):
    options = []
    for i, first in enumerate(segments):
        start = first['start']
        group = []
        for j in range(i, len(segments)):
            s = segments[j]
            if s['end'] - start > target + 12 and group:
                break
            group.append(s)
            duration = s['end'] - start
            if duration >= target:
                break
        if not group:
            continue
        end = group[-1]['end']
        duration = end - start
        if duration < minimum or duration > target + 15:
            continue
        text = ' '.join(s['text'] for s in group)
        score = min(4, len(text.split()) / duration) + min(4, len(HOOKS.findall(text))) * .65
        score += .6 if '?' in text[:150] else 0
        score -= abs(duration - target) / target
        # Penalize sponsor language, repeated filler, incomplete openings/endings.
        score -= 2.0 * min(2,len(re.findall(r'\b(cupom|patrocinador|patrocinado|link na descri[cç][aã]o|use o c[oó]digo|sponsor|promo code|discount code)\b',text,re.I)))
        score -= .7 if re.match(r'^(e|mas|ent[aã]o|porque|and|but|so)\b',text,re.I) else 0
        score += .5 if text.rstrip().endswith(('.', '!', '?')) else -.4
        score -= .5 if len(set(text.lower().split()))/max(1,len(text.split())) < .45 else 0
        options.append({'start':start,'end':end,'text':text,'score':round(score,3)})
    selected = []
    for opt in sorted(options, key=lambda x: x['score'], reverse=True):
        if all(min(opt['end'], s['end']) <= max(opt['start'], s['start']) for s in selected):
            selected.append(opt)
            if len(selected) == (max(count,24) if rank_model else count):
                break
    if rank_model:
        try:
            from smartedit import rank_local
            print('Classificando trechos com Ollama local...',flush=True)
            ranked=rank_local(selected,count,rank_model)
            if ranked: return ranked
            print('O modelo nao selecionou nenhum trecho; usando heuristica.',flush=True)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print('Ranking local indisponivel; usando heuristica:',exc,flush=True)
    return selected[:count]


def timestamp(seconds):
    cs = max(0, round(seconds * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f'{h}:{m:02}:{s:02}.{cs:02}'


def write_subtitles(path, segments, start, end, preset='viral'):
    font, margin, outline = (74, 480, 6) if preset != 'clean' else (66,330,5)
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,{font},&H00FFFFFF,&H0000FFFF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,{outline},2,2,96,132,{margin},1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines=[header]
    def clean(text):
        return text.replace('\\',' ').replace('{','(').replace('}',')').replace('\n',' ').replace('\r',' ').strip()
    def event(a,b,text):
        if round((b-start)*100)>round((a-start)*100):
            lines.append(f'Dialogue: 0,{timestamp(a-start)},{timestamp(b-start)},Default,,0,0,0,,{text}\n')
    words=[]
    for seg in segments:
        words.extend(w for w in seg.get('words',[]) if w.get('start') is not None and w.get('end') is not None and w['end']>start and w['start']<end and clean(w['word']))
    words.sort(key=lambda w:w['start'])
    groups=[]; group=[]
    for w in words:
        if group and (len(group)>=4 or sum(len(v['word']) for v in group)+len(w['word'])>24 or w['start']-group[-1]['end']>.65 or group[-1]['word'].strip().endswith(('.','!','?'))):
            groups.append(group); group=[]
        group.append(w)
    if group: groups.append(group)
    for group in groups:
        a=max(start,group[0]['start']); b=min(end,group[-1]['end'])
        if b<=a: continue
        tokens=[clean(w['word']) for w in group]
        if preset=='clean': event(a,b,' '.join(tokens)); continue
        tokens=[t.upper() for t in tokens]
        for i,w in enumerate(group):
            t0=max(a,w['start']); t1=min(b,group[i+1]['start'] if i+1<len(group) else b)
            t1=max(t0,t1)
            text=' '.join((r'{\c&H00DFFF&}'+t+r'{\c&HFFFFFF&}') if j==i else t for j,t in enumerate(tokens))
            event(t0,t1,text)
    path.write_text(''.join(lines),encoding='utf-8')


def render(video, output, segments, clip, framing, resolution=720, threads=2, fps=30, captions='viral', encoder='cpu'):
    from smartedit import face_commands, encoder_args
    start,end=clip['start'],clip['end']
    width,height=(720,1280) if resolution==720 else (1080,1920)
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d)
        write_subtitles(folder/'captions.ass',segments,start,end,captions)
        if framing == 'split':
            half = height // 2
            panel = f'scale={width}:{half}:force_original_aspect_ratio=increase:force_divisible_by=2,crop={width}:{half},setsar=1'
            vf = (f'[0:v:0]split=2[a][b];'
                  f'[a]crop=trunc(iw/4)*2:ih:0:0,{panel}[top];'
                  f'[b]crop=trunc(iw/4)*2:ih:iw-ow:0,{panel}[bottom];'
                  f'[top][bottom]vstack=inputs=2')
        elif framing in ('crop','track','left','right'):
            vf=f'scale={width}:{height}:force_original_aspect_ratio=increase:force_divisible_by=2'
            track=False
            if framing=='track':
                try: track=face_commands(video,start,end-start,folder,width,height)
                except (ImportError,RuntimeError,ValueError,OSError,subprocess.SubprocessError) as exc:
                    print('Rastreamento indisponivel; recorte central:',exc,flush=True)
                if not track: print('Sem rastreamento neste trecho; recorte central.',flush=True)
            if framing in ('left','right'):
                center = .25 if framing == 'left' else .75
                vf += f",crop={width}:{height}:x='max(0,min(iw-ow,iw*{center}-ow/2))':y=(ih-oh)/2"
            else:
                vf+=f',sendcmd=f=track.txt,crop@follow={width}:{height}' if track else f',crop={width}:{height}'
            vf+=',setsar=1'
        else:
            vf=f'scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1'
        vf+=f',fps={fps},ass=captions.ass'
        enc=encoder_args(encoder,threads)
        cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-filter_threads','1','-threads',str(threads),'-ss',str(start),'-i',str(video.resolve()),'-t',str(end-start),'-map','0:a:0?']
        if framing == 'split':
            cmd += ['-filter_complex_threads','1','-filter_complex',vf+'[vout]','-map','[vout]']
        else:
            cmd += ['-map','0:v:0','-vf',vf]
        tail=['-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',str(output.resolve())]
        try: subprocess.run(cmd+enc+tail,cwd=d,check=True)
        except subprocess.CalledProcessError:
            if 'h264_nvenc' not in enc: raise
            print('Falha NVENC; tentando CPU.',flush=True)
            subprocess.run(cmd+encoder_args('cpu',threads)+tail,cwd=d,check=True)


def main():
    p = argparse.ArgumentParser(description='Gera clipes verticais legendados de um video local.')
    p.add_argument('video', nargs='?', type=Path)
    p.add_argument('--fps', type=int, choices=[30,60], default=30)
    p.add_argument('--clips', type=int, default=2)
    p.add_argument('--resolution', type=int, choices=[720,1080], default=720)
    p.add_argument('--cpu-threads', type=int, choices=range(1,13), default=3)
    p.add_argument('--beam-size', type=int, choices=range(1,6), default=2)
    p.add_argument('--seconds', type=int, default=35)
    p.add_argument('--model', default='base')
    p.add_argument('--minimum', type=int, default=12, help='Duracao minima em segundos; use 61 para cortes longos')
    p.add_argument('--reuse-transcript', action='store_true', help='Reutiliza transcricao existente se fonte e configuracao forem identicas')
    p.add_argument('--language', default=None, help='pt, en ou omitir para detectar')
    p.add_argument('--framing', choices=['fit','crop','track','left','right','split'], default='crop')
    p.add_argument('--captions',choices=['clean','viral'],default='viral')
    p.add_argument('--encoder',choices=['cpu','auto','gpu'],default='auto')
    p.add_argument('--rank-model',default=None)
    args = p.parse_args()
    if not 1 <= args.clips <= 30 or not 15 <= args.seconds <= 120 or not 1 <= args.minimum <= args.seconds:
        p.error('Use 1-30 clipes, 15-120 segundos e minimo entre 1 e a duracao alvo.')
    if not shutil.which('ffmpeg'):
        p.error('FFmpeg nao encontrado. Instale e reabra o terminal.')
    video = args.video
    if video is None:
        videos = [x for x in (ROOT/'input').iterdir() if x.suffix.lower() in {'.mp4','.mkv','.mov','.webm','.avi'}]
        if len(videos) != 1:
            p.error('Coloque exatamente um video na pasta input ou informe o caminho do video.')
        video = videos[0]
    if not video.is_file():
        p.error('Arquivo de video nao encontrado.')
    dest = ROOT/'output'/video.stem
    dest.mkdir(parents=True,exist_ok=True)
    cache = dest/'transcript.json'
    meta = dest/'transcript_meta.json'
    stat = video.stat()
    signature = {'source':str(video.resolve()),'bytes':stat.st_size,'mtime_ns':stat.st_mtime_ns,'model':args.model,'language':args.language,'beam_size':args.beam_size}
    if args.reuse_transcript and cache.is_file() and meta.is_file() and json.loads(meta.read_text(encoding='utf-8')).get('signature') == signature:
        print('Reutilizando transcricao...')
        segments = json.loads(cache.read_text(encoding='utf-8'))
        detected = json.loads(meta.read_text(encoding='utf-8'))['detected_language']
    else:
        from faster_whisper import WhisperModel
        print('Carregando modelo e transcrevendo...')
        model = WhisperModel(args.model,device='cpu',compute_type='int8',cpu_threads=args.cpu_threads, num_workers=1)
        result, info = model.transcribe(str(video),language=args.language,word_timestamps=True,vad_filter=True,beam_size=args.beam_size)
        segments = [{'start':s.start,'end':s.end,'text':s.text.strip(),'words':[{'start':w.start,'end':w.end,'word':w.word} for w in (s.words or [])]} for s in result]
        detected = info.language
        del result, model
        cache.write_text(json.dumps(segments,ensure_ascii=False,indent=2),encoding='utf-8')
        meta.write_text(json.dumps({'signature':signature,'detected_language':detected},ensure_ascii=False,indent=2),encoding='utf-8')
    clips = candidates(segments,args.clips,args.seconds,args.minimum,args.rank_model)
    # Cada tentativa preserva os arquivos produzidos nas tentativas anteriores.
    from datetime import datetime
    run_dir = dest / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    run_dir.mkdir()
    if not clips:
        print('Nao encontrei trechos de fala longos o suficiente. Veja transcript.json.')
        return
    for i, clip in enumerate(clips,1):
        name = f'clip_{i:02}.mp4'
        print(f'Renderizando {i}/{len(clips)}: {clip["start"]:.1f}s - {clip["end"]:.1f}s')
        render(video,run_dir/name,segments,clip,args.framing,args.resolution,min(args.cpu_threads,2),args.fps,args.captions,args.encoder)
        clip['language'] = detected
        clip['duration'] = round(clip['end']-clip['start'],3)
        clip['status'] = 'needs_review'
        clip['file'] = name
    (run_dir/'clips.json').write_text(json.dumps(clips,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Concluido! {len(clips)} clipe(s) em {run_dir}')


if __name__ == '__main__':
    main()
