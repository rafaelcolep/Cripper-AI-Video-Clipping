"""Processamento sob demanda de VODs autorizados, sem fallback silencioso para video inteiro."""
import argparse
import hashlib
import json
import math
import subprocess
import tempfile
import time
import faulthandler
faulthandler.enable()
from datetime import datetime
from pathlib import Path

from cripper import candidates, render
from cliphunter import ROOT, ytdlp, fetch


def probe(path):
    r = subprocess.run(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_type','-of','json',str(path)],check=True,capture_output=True,text=True)
    info = json.loads(r.stdout)
    return float(info['format']['duration']), {s['codec_type'] for s in info.get('streams',[])}


def downloaded(folder, prefix):
    files = [p for p in folder.glob(prefix+'.*') if p.is_file() and p.suffix.lower() not in ('.part','.ytdl','.json')]
    if len(files)!=1:
        raise RuntimeError('Arquivo final nao identificado: '+prefix)
    return files[0]


def save_json(path, value):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
    tmp.replace(path)


def transcribe_chunks(audio, work, args, checkpoint, signature):
    from speech_engine import Transcriber
    print('Verificando arquivo de audio...', flush=True)
    duration, streams = probe(audio)
    if not math.isfinite(duration) or duration<=0 or 'audio' not in streams or 'video' in streams:
        raise RuntimeError('Esperava um arquivo somente de audio.')
    partial = json.loads(checkpoint.read_text(encoding='utf-8')) if checkpoint.exists() else {}
    if partial.get('signature') != signature or partial.get('audio_duration') != duration:
        partial = {}
    segments = partial.get('segments', [])
    detected = partial.get('language')
    first = partial.get('next_offset', 0)
    engine = Transcriber(
        args.model, args.transcription_device,
        args.threads, args.beam_size
    )
    print('Whisper carregado. Iniciando transcricao.', flush=True)
    if first:
        print(f'Retomando de {first/60:.1f} min.', flush=True)
    started = time.monotonic()
    last = 0
    for offset in range(first,math.ceil(duration),600):
        print(f'Preparando bloco: {offset/60:.1f} / {duration/60:.1f} min',flush=True)
        wav=work/'chunk.wav'
        subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-threads','2','-ss',str(offset),'-i',str(audio),'-t','600','-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',str(wav)],check=True)
        print('Audio preparado. Reconhecendo falas...',flush=True)
        def report(segment):
            nonlocal last
            now = time.monotonic()
            if now-last >= 10:
                pos = min(duration, offset+segment.end)
                print(f'Progresso aproximado: {100*pos/duration:.1f}% | {pos/60:.1f}/{duration/60:.1f} min | tempo desta sessao: {(now-started)/60:.1f} min', flush=True)
                last = now

        block, info = engine.read_block(wav, detected, report)
        for segment in block:
            segments.append({
                'start': segment.start+offset,
                'end': segment.end+offset,
                'text': segment.text.strip(),
                'words': [
                    {'start': w.start+offset, 'end': w.end+offset, 'word': w.word, 'probability': getattr(w, 'probability', None)}
                    for w in (segment.words or [])
                    if w.start is not None and w.end is not None
                ]
            })

        if detected is None and segments:
            detected = info.language
        save_json(checkpoint, {'signature':signature,'audio_duration':duration,'next_offset':offset+600,'segments':segments,'language':detected})
        print(f'Bloco salvo: {100*min(duration,offset+600)/duration:.1f}%',flush=True)
        wav.unlink()
    engine.close()
    return segments, detected


def shifted(segments, offset, end):
    return [{'start':s['start']-offset,'end':s['end']-offset,'text':s['text'],'words':[dict(w,start=w['start']-offset,end=w['end']-offset) for w in s['words']]} for s in segments if s['end']>offset and s['start']<end]


def video_section(url, start, end, quality, work, prefix, fps=30):
    ytdlp('--no-playlist','--windows-filenames','--no-live-from-start','--match-filter','!is_live & live_status !=? is_upcoming','-f',f'bv[height<={quality}][fps<={fps}][vcodec^=avc1]+ba/b[height<={quality}][fps<={fps}][vcodec^=avc1]/bv[height<={quality}][fps<={fps}]+ba/b[height<={quality}][fps<={fps}]/bv[height<={quality}]+ba/b[height<={quality}]','--merge-output-format','mp4','--download-sections',f'*{start:.3f}-{end:.3f}','--force-keyframes-at-cuts','--downloader-args','ffmpeg_i:-threads 2','--downloader-args','ffmpeg_o:-threads 2 -preset veryfast','-o',str(work/(prefix+'.%(ext)s')),'--',url)
    path=downloaded(work,prefix)
    length, streams=probe(path)
    if not {'video','audio'} <= streams or abs(length-(end-start))>2:
        raise RuntimeError('A fonte nao retornou o trecho esperado. Nenhum download integral sera iniciado.')
    return path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('url'); p.add_argument('--mode',choices=['audio','full','download'],default='audio')
    p.add_argument('--quality',type=int,choices=[720,1080],default=1080)
    p.add_argument('--resolution',type=int,choices=[720,1080],default=1080)
    p.add_argument('--threads',type=int,choices=[2,4,6],default=4)
    p.add_argument('--model',choices=['tiny','base','small'],default='base')
    p.add_argument('--beam-size',type=int,choices=[1,5],default=1)
    p.add_argument('--transcription-device',choices=['auto','cpu','cuda'],default='cpu')
    p.add_argument('--clips',type=int,choices=range(1,11),default=2)
    p.add_argument('--seconds',type=int,choices=[25,35,65],default=35)
    p.add_argument('--fps',type=int,choices=[30,60],default=30)
    p.add_argument('--framing',choices=['fit','crop','track','left','right','split'],default='crop')
    p.add_argument('--captions',choices=['clean','viral'],default='viral')
    p.add_argument('--encoder',choices=['cpu','auto','gpu'],default='auto')
    p.add_argument('--rank-model',default=None)
    p.add_argument('--selection', choices=['quick','smart'], default='quick')
    p.add_argument('--category', choices=['auto','humor','stories','opinions','curiosity','education','emotion'], default='auto')
    p.add_argument('--min-score', type=int, choices=[0, 50, 65, 80], default=65)
    p.add_argument('--refine-captions', action='store_true')
    a=p.parse_args()
    if a.refine_captions and a.mode != 'audio':
        p.error('Refinamento disponivel no modo audio.')
    if a.mode != 'audio' and (a.transcription_device != 'cpu' or a.beam_size != 1):
        p.error('Novas opcoes de transcricao disponiveis no modo audio.')
    if a.selection == "smart" and a.mode != "audio":
        p.error("Seleção inteligente v0.8 disponível no modo audio.")
    info=json.loads(ytdlp('--no-playlist','--dump-single-json','--skip-download','--',a.url,capture=True).stdout)
    duration=info.get('duration')
    if info.get('_type') in ('playlist','multi_video') or info.get('is_live') or info.get('live_status') in ('is_live','is_upcoming','post_live') or not isinstance(duration,(int,float)) or not math.isfinite(duration) or duration<=0:
        p.error('Use o link de um unico video/clipe gravado com duracao conhecida, nao de uma live em andamento.')
    print(f'Fonte: {info.get("title",a.url)} | {duration/60:.1f} min',flush=True)
    key='hunter_'+hashlib.sha256(a.url.encode()).hexdigest()[:20]+'_'+str(a.quality)
    dest=ROOT/'output'/key
    if a.mode in ('full','download'):
        from cliphunter import INPUT
        INPUT.mkdir(exist_ok=True)
        if duration>1800 and input('Download de video completo longo. Confirmar [s/N]? ').strip().lower()!='s':
            return
        video=fetch({'url':a.url},key,a.quality)
        if a.mode=='full':
            import sys
            subprocess.run([sys.executable,str(ROOT/'cripper.py'),str(video),'--clips',str(a.clips),'--seconds',str(a.seconds),'--minimum',str(61 if a.seconds==65 else 5),'--resolution',str(a.resolution),'--cpu-threads',str(a.threads),'--beam-size','1','--model',a.model,'--framing',a.framing,'--fps',str(a.fps),'--reuse-transcript','--captions',a.captions,'--encoder',a.encoder]+(['--rank-model',a.rank_model] if a.rank_model else []),check=True)
        return
    dest.mkdir(parents=True,exist_ok=True)
    save_json(dest/'source.json', {'title':info.get('title') or a.url,'url':a.url,'id':info.get('id'),'extractor':info.get('extractor_key')})
    from speech_engine import cache_tag
    tag = cache_tag(a.model, a.beam_size, a.transcription_device)
    cache = dest/f'transcript_audio_{tag}.json'
    signature={'url':a.url,'id':info.get('id'),'duration':duration,'model':a.model,'version':1}
    if tag != a.model:
        signature.update(
            beam_size=a.beam_size,
            device=a.transcription_device,
            version=2
        )
    with tempfile.TemporaryDirectory(prefix='cripper_') as temp:
        work=Path(temp)
        cached=json.loads(cache.read_text(encoding='utf-8')) if cache.exists() else {}
        if cached.get('signature')==signature:
            segments,language=cached['segments'],cached['language']
            print('Transcricao em cache reutilizada.',flush=True)
        else:
            audio_cache=dest/'audio_cache'
            audio_cache.mkdir(exist_ok=True)
            checkpoint=dest/f'partial_{tag}.json'
            try:
                audio=downloaded(audio_cache,'audio')
                actual, streams=probe(audio)
                if streams != {'audio'} or abs(actual-duration)>max(5,duration*.02):
                    raise RuntimeError('Audio em cache invalido; remova o arquivo de audio_cache e tente novamente.')
                print('Reutilizando audio local:',audio,flush=True)
            except RuntimeError as e:
                if not str(e).startswith('Arquivo final nao identificado:'):
                    raise
                print('Baixando SOMENTE audio. O arquivo sera preservado ate a transcricao terminar.',flush=True)
                ytdlp('--no-playlist','--no-live-from-start','--match-filter','!is_live & live_status !=? is_upcoming','-f','ba','-o',str(audio_cache/'audio.%(ext)s'),'--',a.url)
                audio=downloaded(audio_cache,'audio')
            segments,language=transcribe_chunks(audio,work,a,checkpoint,signature)
            save_json(cache, {'signature':signature,'segments':segments,'language':language})
            checkpoint.unlink(missing_ok=True)
            audio.unlink()
        minimum = 61 if a.seconds==65 else 5
        if a.selection == 'smart':
            from semantic import select
            shortlist = candidates(segments, 24, a.seconds, max(minimum, int(a.seconds*.7)))
            clips = select(shortlist, a.clips, a.category, dest/'semantic_cache', min_score=a.min_score)
        else:
            clips=candidates(segments,a.clips,a.seconds,minimum,a.rank_model)
        if not clips:
            print('Nenhum trecho de fala adequado. Transcricao preservada.'); return
        print('Trechos sugeridos:')
        for i,c in enumerate(clips,1):
            print(f'{i}. {c["start"]:.1f}s - {c["end"]:.1f}s | {c["text"][:160]}')
        if input('Baixar e renderizar esses trechos [s/N]? ').strip().lower()!='s': return
        run=dest/datetime.now().strftime('%Y%m%d_%H%M%S_%f'); run.mkdir()
        finished=[]
        for i,c in enumerate(clips,1):
            start,end=c['start'],c['end']
            print(f'Extraindo trecho {i}/{len(clips)}...',flush=True)
            path=video_section(a.url,start,end,a.quality,work,f'part_{i}',a.fps)
            name=f'clip_{i:02}.mp4'
            relative=dict(c,start=0,end=end-start)
            print(f'Renderizando clipe {i}/{len(clips)}...',flush=True)
            original_segments = shifted(segments,start,end)
            clip_segments = original_segments
            refinement = {'status': 'disabled'}

            if a.refine_captions:
                from caption_refine import refine_clip

                clip_segments, refinement = refine_clip(
                    path,
                    original_segments,
                    end-start,
                    language,
                    a.transcription_device,
                    a.threads
                )
            render(path,run/name,clip_segments,relative,a.framing,a.resolution,min(a.threads,2),a.fps,a.captions,a.encoder)
            finished.append(dict(c,file=name,language=language,status='needs_review',source_url=a.url,source_title=info.get('title') or a.url,category=a.category if a.selection=='smart' else None))
            finished[-1]['editor'] = {
                'version': 1,
                'segments': clip_segments,
                'original_segments': original_segments if refinement['status'] == 'refined' else None,
                'refinement': refinement,
                'start': start,
                'end': end,
                'settings': {
                    'framing': a.framing,
                    'quality': a.quality,
                    'resolution': a.resolution,
                    'captions': a.captions,
                    'encoder': a.encoder,
                    'fps': a.fps
                }
            }
            save_json(run/'clips.json', finished)
            path.unlink()
        print('Clipes em:',run,flush=True)

if __name__=='__main__':
    try: main()
    except KeyboardInterrupt:
        print('Interrompido. Audio e blocos concluidos permanecem no cache, se disponiveis.',flush=True); raise SystemExit(130)
    except (RuntimeError,ValueError,OSError,subprocess.CalledProcessError) as e:
        print('Falha:',e); print('Nenhum fallback automatico para download integral.'); raise SystemExit(1)
