"""Processamento sob demanda de VODs autorizados, sem fallback silencioso para video inteiro."""
import argparse
import hashlib
import json
import math
import subprocess
import tempfile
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


def transcribe_chunks(audio, work, args):
    from faster_whisper import WhisperModel
    duration, streams = probe(audio)
    if not math.isfinite(duration) or duration<=0 or 'audio' not in streams or 'video' in streams:
        raise RuntimeError('Esperava um arquivo somente de audio.')
    model = WhisperModel(args.model, device='cpu', compute_type='int8', cpu_threads=args.threads,num_workers=1)
    segments=[]
    detected=None
    for offset in range(0,math.ceil(duration),600):
        print(f'Transcrevendo audio: {offset/60:.0f} / {duration/60:.1f} min',flush=True)
        wav=work/'chunk.wav'
        subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-ss',str(offset),'-i',str(audio),'-t','600','-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',str(wav)],check=True)
        result, info=model.transcribe(str(wav),language=detected,word_timestamps=True,vad_filter=True,beam_size=1)
        for s in result:
            segments.append({'start':s.start+offset,'end':s.end+offset,'text':s.text.strip(),'words':[{'start':w.start+offset,'end':w.end+offset,'word':w.word} for w in (s.words or []) if w.start is not None and w.end is not None]})
        if detected is None and segments:
            detected=info.language
        wav.unlink()
    return segments, detected


def shifted(segments, offset, end):
    return [{'start':s['start']-offset,'end':s['end']-offset,'text':s['text'],'words':[dict(w,start=w['start']-offset,end=w['end']-offset) for w in s['words']]} for s in segments if s['end']>offset and s['start']<end]


def video_section(url, start, end, quality, work, prefix):
    ytdlp('--no-playlist','--windows-filenames','--no-live-from-start','--match-filter','!is_live & live_status !=? is_upcoming','-f',f'bv*[height<={quality}]+ba/b[height<={quality}]','--merge-output-format','mp4','--download-sections',f'*{start:.3f}-{end:.3f}','--force-keyframes-at-cuts','-o',str(work/(prefix+'.%(ext)s')),'--',url)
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
    p.add_argument('--clips',type=int,choices=range(1,11),default=2)
    p.add_argument('--seconds',type=int,choices=[25,35,65],default=35)
    p.add_argument('--fps',type=int,choices=[30,60],default=30)
    p.add_argument('--framing',choices=['fit','crop'],default='fit')
    a=p.parse_args()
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
            subprocess.run([sys.executable,str(ROOT/'cripper.py'),str(video),'--clips',str(a.clips),'--seconds',str(a.seconds),'--minimum',str(61 if a.seconds==65 else 5),'--resolution',str(a.resolution),'--cpu-threads',str(a.threads),'--beam-size','1','--model',a.model,'--framing',a.framing,'--fps',str(a.fps),'--reuse-transcript'],check=True)
        return
    dest.mkdir(parents=True,exist_ok=True)
    cache=dest/f'transcript_audio_{a.model}.json'
    signature={'url':a.url,'id':info.get('id'),'duration':duration,'model':a.model,'version':1}
    with tempfile.TemporaryDirectory(prefix='cripper_') as temp:
        work=Path(temp)
        cached=json.loads(cache.read_text(encoding='utf-8')) if cache.exists() else {}
        if cached.get('signature')==signature:
            segments,language=cached['segments'],cached['language']
            print('Transcricao em cache reutilizada.',flush=True)
        else:
            print('Baixando SOMENTE audio. Se a fonte nao oferecer audio separado, esta operacao falhara.',flush=True)
            ytdlp('--no-playlist','--no-live-from-start','--match-filter','!is_live & live_status !=? is_upcoming','-f','ba','-o',str(work/'audio.%(ext)s'),'--',a.url)
            audio=downloaded(work,'audio')
            segments,language=transcribe_chunks(audio,work,a)
            tmp=cache.with_suffix('.tmp'); tmp.write_text(json.dumps({'signature':signature,'segments':segments,'language':language},ensure_ascii=False),encoding='utf-8'); tmp.replace(cache)
            audio.unlink()
        clips=candidates(segments,a.clips,a.seconds,61 if a.seconds==65 else 5)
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
            path=video_section(a.url,start,end,a.quality,work,f'part_{i}')
            name=f'clip_{i:02}.mp4'
            relative=dict(c,start=0,end=end-start)
            render(path,run/name,shifted(segments,start,end),relative,a.framing,a.resolution,min(a.threads,2),a.fps)
            finished.append(dict(c,file=name,language=language,status='needs_review',source_url=a.url))
            (run/'clips.json').write_text(json.dumps(finished,ensure_ascii=False,indent=2),encoding='utf-8')
            path.unlink()
        print('Clipes em:',run,flush=True)

if __name__=='__main__':
    try: main()
    except (RuntimeError,ValueError,OSError,subprocess.CalledProcessError) as e:
        print('Falha:',e); print('Nenhum fallback automatico para download integral.'); raise SystemExit(1)
