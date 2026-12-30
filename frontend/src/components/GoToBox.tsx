import { type FormEvent, useState } from 'react';
import { fmtLatLon, parseLatLon } from '../lib/format';

interface GoToBoxProps {
  hasMarker: boolean;
  onGo: (lat: number, lon: number) => void;
  onClear: () => void;
}

/** "Go to coordinates": type "lat, lon" in decimal degrees, the map flies there and drops a marker. */
export function GoToBox({ hasMarker, onGo, onClear }: GoToBoxProps) {
  const [text, setText] = useState('');
  const [message, setMessage] = useState<{ tone: 'error' | 'ok'; text: string } | null>(null);

  function submit(e: FormEvent) {
    e.preventDefault();
    const parsed = parseLatLon(text);
    if (!parsed.ok) {
      setMessage({ tone: 'error', text: parsed.message });
      return;
    }
    setMessage(
      parsed.swapped
        ? { tone: 'ok', text: `Read as lat, lon = ${fmtLatLon(parsed.lat, parsed.lon, 4)}. The two numbers were swapped.` }
        : null,
    );
    onGo(parsed.lat, parsed.lon);
  }

  return (
    <form className="goto" onSubmit={submit} role="search" aria-label="Go to coordinates">
      <label htmlFor="goto-input" className="goto-label">
        Go to
      </label>
      <input
        id="goto-input"
        type="text"
        inputMode="text"
        autoComplete="off"
        spellCheck={false}
        placeholder="lat, lon   e.g. -30.75, 121.47"
        value={text}
        aria-invalid={message?.tone === 'error'}
        aria-describedby={message ? 'goto-message' : undefined}
        onChange={(e) => {
          setText(e.target.value);
          if (message) setMessage(null);
        }}
      />
      <button type="submit" className="btn btn-primary">
        Go
      </button>
      {hasMarker && (
        <button
          type="button"
          className="btn btn-quiet"
          onClick={() => {
            onClear();
            setMessage(null);
          }}
        >
          Clear marker
        </button>
      )}
      {message && (
        <p id="goto-message" className={`goto-message tone-${message.tone}`} role="status">
          {message.text}
        </p>
      )}
    </form>
  );
}
