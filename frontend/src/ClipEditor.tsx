import {useRef, useState} from 'react';

type Word = {
    word: string;
    start: number | null;
    end: number | null;
};

type EditorData = {
    version: number;
    start: number;
    end: number;
    segments: {words?: Word[]}[];
    draft?: Record<string, string>;
};

export default function ClipEditor(
    {path, src, busy}: {path: string; src: string; busy: boolean}
) {
    const [open, setOpen] = useState(false);
    const [data, setData] = useState<EditorData | null>(null);
    const [edits, setEdits] = useState<Record<string, string>>({});
    const [loading, setLoading] = useState(false);
    const [message, setMessage] = useState('');
    const [time, setTime] = useState(0);
    const player = useRef<HTMLVideoElement>(null);

    async function load() {
        setOpen(true);
        setLoading(true);
        setMessage('');
        setData(null);
        setTime(0);

        try {
            const response = await fetch(
                '/api/clips/editor?path=' + encodeURIComponent(path),
                {cache: 'no-store'}
            );

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.detail || 'Editor indisponivel.');
            }

            setData(result);
            setEdits(result.draft || {});
        } catch (error) {
            setMessage(error instanceof Error ? error.message : 'Falha ao abrir.');
        } finally {
            setLoading(false);
        }
    }

    async function save() {
        setLoading(true);
        setMessage('');

        try {
            const response = await fetch('/api/clips/editor', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({path, edits})
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.detail || 'Falha ao salvar.');
            }

            setMessage('Rascunho salvo: ' + result.count + ' palavra(s) alterada(s).');
        } catch (error) {
            setMessage(error instanceof Error ? error.message : 'Falha ao salvar.');
        } finally {
            setLoading(false);
        }
    }

    const rows = data?.segments.flatMap((segment, i) =>
        (segment.words || []).map((word, j) => ({
            ...word,
            id: `${i}:${j}`
        }))
    ).filter(word =>
        word.start !== null &&
        word.end !== null &&
        word.word.trim()
    ).sort((a, b) => (a.start || 0) - (b.start || 0)) || [];

    const current = rows.find(word =>
        (word.start ?? 0) <= time && time < (word.end ?? 0)
    );

    function update(id: string, value: string, original: string) {
        setEdits(previous => {
            const next = {...previous};

            if (value === original.trim()) {
                delete next[id];
            } else {
                next[id] = value;
            }

            return next;
        });
        setMessage('');
    }

    if (!open) {
        return <button type="button" className="secondary-button"
            disabled={busy} onClick={() => void load()}>
            Editar clipe
        </button>;
    }

    return <section className="clip-editor">
        <div className="editor-heading">
            <strong>Editor de palavras</strong>
            <button type="button" className="secondary-button"
                disabled={loading} onClick={() => setOpen(false)}>
                Fechar
            </button>
        </div>

        {loading && <p className="hint">Processando...</p>}
        {message && <p role="status">{message}</p>}

        {data && <>
            <p className="hint">Video original para ouvir e localizar as falas.</p>

            <video
                ref={player}
                controls
                preload="metadata"
                src={src}
                onTimeUpdate={e => setTime(e.currentTarget.currentTime)}
            />

            <div className="editor-caption">
                {current ? edits[current.id] ?? current.word : '...'}
            </div>

            <p className="hint">
                Previa textual da palavra editada.
                O MP4 original permanece intacto.
            </p>

            <div className="editor-words">
                {rows.map(word => <div className="editor-word" key={word.id}>
                    <button type="button" className="secondary-button"
                        onClick={() => {
                            if (player.current) {
                                player.current.currentTime = Math.max(0, word.start || 0);
                                setTime(Math.max(0, word.start || 0));
                            }
                        }}>
                        {(word.start || 0).toFixed(1)}s
                    </button>

                    <input
                        aria-label={'Palavra original: ' + word.word.trim()}
                        maxLength={80}
                        disabled={loading}
                        value={edits[word.id] ?? word.word.trim()}
                        onChange={e => update(word.id, e.target.value, word.word)}
                    />

                    {word.id in edits && <button type="button"
                        className="secondary-button"
                        disabled={loading}
                        onClick={() => update(word.id, word.word.trim(), word.word)}>
                        Desfazer
                    </button>}
                </div>)}
            </div>

            <p className="hint">
                {Object.keys(edits).length} palavra(s) modificada(s).
            </p>

            <div className="editor-heading">
                <button type="button" className="secondary-button"
                    disabled={loading}
                    onClick={() => setEdits({})}>
                    Restaurar palavras
                </button>

                <button type="button" className="primary"
                    disabled={loading || busy}
                    onClick={() => void save()}>
                    Salvar edicao
                </button>
            </div>
        </>}
    </section>;
}
