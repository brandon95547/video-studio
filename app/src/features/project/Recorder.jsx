import { useEffect, useRef, useState } from 'react';
import { Button } from '../../shared/ui/controls.jsx';
import { Dialog } from '../../shared/ui/Dialog.jsx';

const COUNT = 3;

/** Records the microphone, or the camera with it. Nothing is kept until onDone gets the file. */
export default function Recorder({ face, line, onDone, onClose }) {
  const [state, setState] = useState('opening'); // opening, ready, counting, recording
  const [count, setCount] = useState(COUNT);
  const [error, setError] = useState('');
  const stream = useRef(null);
  const recorder = useRef(null);
  const view = useRef(null);
  const finish = useRef(onDone);

  useEffect(() => {
    finish.current = onDone;
  });

  useEffect(() => {
    let left = false;
    const video = face && { width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 30 } };
    navigator.mediaDevices.getUserMedia({ audio: true, video }).then(
      (opened) => {
        if (left) {
          opened.getTracks().forEach((t) => t.stop());
          return;
        }
        stream.current = opened;
        if (view.current) view.current.srcObject = opened;
        setState('ready');
      },
      () =>
        setError(`The ${face ? 'camera' : 'microphone'} couldn’t be opened. Allow it for this page, then try again.`),
    );
    return () => {
      left = true;
      if (recorder.current) recorder.current.onstop = null;
      stream.current?.getTracks().forEach((t) => t.stop());
    };
  }, [face]);

  useEffect(() => {
    if (state !== 'counting') return undefined;
    const timer = setTimeout(() => {
      if (count > 1) {
        setCount(count - 1);
        return;
      }
      const parts = [];
      const made = new MediaRecorder(stream.current);
      made.ondataavailable = (e) => parts.push(e.data);
      made.onstop = () => finish.current(new Blob(parts, { type: made.mimeType }));
      made.start();
      recorder.current = made;
      setState('recording');
    }, 800);
    return () => clearTimeout(timer);
  }, [state, count]);

  return (
    <Dialog title={face ? 'Film your face' : 'Record your voice'} onClose={onClose}>
      {face && (
        <>
          <video ref={view} className="mirror" autoPlay muted playsInline />
          <p className="hint">Face the light, keep your whole face in view, and act it out. Big looks read best.</p>
        </>
      )}
      <p className="read-line">{line || 'This shot has no words. Make any sound, or just act.'}</p>
      {error && <p className="notice bad">{error}</p>}
      <div className="dialog-actions">
        <Button onClick={onClose}>Cancel</Button>
        {state === 'recording' ? (
          <Button kind="primary" onClick={() => recorder.current.stop()}>
            <span className="dot" aria-hidden="true" /> Stop and use it
          </Button>
        ) : (
          <Button
            kind="primary"
            disabled={state !== 'ready'}
            onClick={() => {
              setCount(COUNT);
              setState('counting');
            }}
          >
            {state === 'counting' ? `Starting in ${count}` : 'Start recording'}
          </Button>
        )}
      </div>
    </Dialog>
  );
}
