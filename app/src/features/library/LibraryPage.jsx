import { useEffect, useState } from 'react';
import { api } from '../../shared/api.js';
import { freeName, words } from '../../shared/names.js';
import { go } from '../../shared/route.js';
import { useSaved } from '../../shared/useSaved.js';
import { Button, Choices, Field, SaveState } from '../../shared/ui/controls.jsx';
import { Confirm } from '../../shared/ui/Dialog.jsx';
import CharacterForm from './CharacterForm.jsx';
import SceneForm from './SceneForm.jsx';
import { surprise } from './options.js';

const KINDS = {
  characters: { title: 'Characters', one: 'character', Form: CharacterForm },
  scenes: { title: 'Scenes', one: 'scene', Form: SceneForm },
};
const title = (name, item) => item.name ?? words(name);
const picture = (kind, name, version, style = '3d') =>
  `/api/library/${kind}/${name}/picture?v=${version}&style=${style}`;
// A character can be seen as it is drawn, or as the Realistic style's person.
const LOOKS = [
  ['3d', 'Drawn'],
  ['realistic', 'Real person'],
];

function Picture({ src, alt }) {
  const [shown, setShown] = useState('');
  const [failed, setFailed] = useState('');
  useEffect(() => {
    const next = new Image();
    next.onload = () => setShown(src);
    next.onerror = () => setFailed(src);
    next.src = src;
    return () => {
      next.onload = next.onerror = null;
    };
  }, [src]);
  const waiting = shown !== src && failed !== src;
  return (
    <div className={`portrait ${waiting ? 'is-waiting' : ''}`} aria-busy={waiting}>
      {shown && <img src={shown} alt={alt} />}
      {waiting && <span className="chip">Drawing…</span>}
      {failed === src && <span className="chip bad">This picture couldn’t be drawn.</span>}
    </div>
  );
}

function Editor({ kind, name, item, onSaved, onCopy, onDelete }) {
  const { Form, one } = KINDS[kind];
  const draft = useSaved(item, async (value) => {
    await api(`/library/${kind}/${name}`, { method: 'PUT', json: value });
    onSaved(name, value);
  });
  const { value, change } = draft;
  const [look, setLook] = useState('3d');
  const alt = value.about ?? title(name, value);
  return (
    <div className="editor">
      {kind === 'characters' ? (
        <div className="seen">
          <Choices label="Show" value={look} options={LOOKS} onChange={setLook} />
          <Picture src={picture(kind, name, draft.saved, look)} alt={alt} />
        </div>
      ) : (
        <Picture src={picture(kind, name, draft.saved)} alt={alt} />
      )}
      <div className="panel">
        <div className="panel-head">
          <h2>{title(name, value)}</h2>
          <SaveState {...draft} />
        </div>
        {kind === 'characters' && (
          <Field label="Name">
            {(id) => (
              <input
                id={id}
                type="text"
                value={value.name}
                maxLength={40}
                onChange={(e) => change((c) => ({ ...c, name: e.target.value }))}
              />
            )}
          </Field>
        )}
        <Form value={value} change={change} />
        <div className="panel-foot">
          <Button onClick={() => draft.flush().then(() => onCopy(value))}>Make a copy</Button>
          <Button kind="quiet" onClick={onDelete}>
            Delete {one}
          </Button>
        </div>
      </div>
    </div>
  );
}

export default function LibraryPage({ kind, name, library, setLibrary }) {
  const [confirm, setConfirm] = useState(null);
  const [error, setError] = useState('');
  const { title: heading, one } = KINDS[kind];
  const items = library[kind];
  const names = Object.keys(items);
  const open = items[name] ? name : names[0];

  const put = (key, value) => setLibrary((l) => ({ ...l, [kind]: { ...l[kind], [key]: value } }));
  const add = async (value, called) => {
    const key = freeName(called, names, one);
    try {
      await api(`/library/${kind}/${key}`, { method: 'PUT', json: value });
      put(key, value);
      setError('');
      go(kind, key);
    } catch (e) {
      setError(e.message);
    }
  };
  const copy = (from) => (value) => {
    if (kind === 'characters') add({ ...value, name: `${value.name} copy` }, `${value.name} copy`);
    else add(value, `${from} copy`);
  };
  const create = () => {
    if (kind === 'characters') {
      add(surprise({ ...items[names[0]], name: 'New friend', about: 'Made in the studio' }), 'New friend');
    } else add({ ...items[names[0]], about: 'Made in the studio' }, 'New scene');
  };
  const remove = (key) =>
    setConfirm({
      title: `Delete ${title(key, items[key])}?`,
      text: `The ${one} is deleted for good. A ${one} that a video uses can’t be deleted.`,
      label: `Delete ${one}`,
      run: async () => {
        await api(`/library/${kind}/${key}`, { method: 'DELETE' });
        go(kind);
        setLibrary((l) => ({
          ...l,
          [kind]: Object.fromEntries(Object.entries(l[kind]).filter(([k]) => k !== key)),
        }));
      },
    });

  return (
    <div className="page">
      <div className="page-head">
        <h1>{heading}</h1>
        <Button kind="primary" onClick={create}>
          New {one}
        </Button>
      </div>
      {error && <p className="notice bad">{error}</p>}
      <nav className="shelf" aria-label={heading}>
        {names.map((key) => (
          <a key={key} href={`#/${kind}/${key}`} aria-current={key === open ? 'true' : undefined}>
            {title(key, items[key])}
          </a>
        ))}
      </nav>
      <Editor
        key={open}
        kind={kind}
        name={open}
        item={items[open]}
        onSaved={put}
        onCopy={copy(open)}
        onDelete={() => remove(open)}
      />
      {confirm && <Confirm action={confirm} onClose={() => setConfirm(null)} />}
    </div>
  );
}
