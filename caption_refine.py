import math
import time
from speech_engine import Transcriber


def word_count(segments, duration):
    return sum(
        1
        for segment in segments
        for word in segment.get('words', [])
        if word.get('start') is not None
        and word.get('end') is not None
        and word['end'] > 0
        and word['start'] < duration
        and word.get('word', '').strip()
    )


def refine_clip(video, original, duration, language, device, threads):
    engine = None
    started = time.monotonic()

    print('Refinando legendas: Whisper Small | Beam 5', flush=True)

    try:
        engine = Transcriber('small', device, threads, 5)

        block, info = engine.read_block(
            video, language, lambda segment: None
        )

        refined = []

        for segment in block:
            words = []

            for w in segment.words or []:
                if w.start is None or w.end is None:
                    continue

                if not math.isfinite(w.start) or not math.isfinite(w.end):
                    continue

                start = max(0, w.start)
                end = min(duration, w.end)

                if end <= start or not w.word.strip():
                    continue

                probability = getattr(w, 'probability', None)

                words.append({
                    'word': w.word,
                    'start': start,
                    'end': end,
                    'probability': probability
                })

            if words:
                refined.append({
                    'start': words[0]['start'],
                    'end': words[-1]['end'],
                    'text': ''.join(w['word'] for w in words).strip(),
                    'words': words
                })

        before = word_count(original, duration)
        after = word_count(refined, duration)

        if not after or after < before * 0.65:
            raise ValueError('Refinamento incompleto.')

        elapsed = round(time.monotonic() - started, 2)

        print(
            f'Legendas refinadas em {elapsed}s | '
            f'{before} -> {after} palavras',
            flush=True
        )

        return refined, {
            'status': 'refined',
            'model': 'small',
            'beam_size': 5,
            'device': engine.device,
            'seconds': elapsed,
            'original_words': before,
            'refined_words': after
        }

    except (RuntimeError, OSError, ValueError, ImportError) as exc:
        print(f'Refinamento indisponivel: {exc}', flush=True)
        print('Mantendo legendas originais.', flush=True)

        return original, {
            'status': 'fallback',
            'reason': str(exc)
        }

    finally:
        if engine is not None:
            engine.close()
