import { useEffect, useRef, useState } from 'react';
import {
  ACESFilmicToneMapping,
  Box3,
  DirectionalLight,
  PerspectiveCamera,
  PMREMGenerator,
  Scene,
  Vector3,
  WebGLRenderer,
} from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { Button, Choices } from '../../shared/ui/controls.jsx';

export const modelUrl = (name, version = 0) => `/api/figures/${name}/view.glb?v=${version}`;
const ZOOM = 1.35; // how much one press of + or − brings it closer or farther
// Looks to check a character under: the room's soft light, a key light and a rim light behind. Only for looking:
// a shot is lit by its scene.
const LIGHTS = {
  studio: { room: 1, key: [0xffffff, 1.6, [2, 4, 3]], rim: [0xffffff, 0, [0, 3, -4]] },
  daylight: { room: 1.3, key: [0xfff4e0, 3, [1, 6, 2]], rim: [0xcfe2ff, 0.6, [-2, 3, -4]] },
  evening: { room: 0.3, key: [0xff9a4d, 2.2, [4, 1.2, 1]], rim: [0x6f8cff, 1.4, [-3, 2.5, -3]] },
  dramatic: { room: 0.06, key: [0xffffff, 3.2, [4, 2.5, 0.5]], rim: [0xffffff, 2.4, [-2, 3, -3]] },
};
const LOOKS = [
  ['studio', 'Studio'],
  ['daylight', 'Daylight'],
  ['evening', 'Evening'],
  ['dramatic', 'Dramatic'],
];

/**
 * A character's own model in 3D: drag to turn it, scroll or pinch to zoom, Shift-drag, right-drag or two fingers
 * to move it.
 * It faces front and stays still until someone moves it. The drawing in a shot is Blender's; this is for looking.
 */
export default function ModelView({ name, title, version = 0 }) {
  const box = useRef(null);
  const view = useRef(null); // { camera, controls, home, draw }
  const [state, setState] = useState('loading'); // loading, ready or failed
  const [slow, setSlow] = useState(false); // still loading after a moment: say so
  const [look, setLook] = useState('studio');

  useEffect(() => {
    const holder = box.current;
    const renderer = new WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.toneMapping = ACESFilmicToneMapping;
    holder.prepend(renderer.domElement);
    const scene = new Scene();
    const light = new PMREMGenerator(renderer);
    scene.environment = light.fromScene(new RoomEnvironment(), 0.04).texture;
    const key = new DirectionalLight();
    const rim = new DirectionalLight();
    scene.add(key, rim);
    const camera = new PerspectiveCamera(30, 1, 0.01, 100);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = false; // it moves only while someone moves it
    const draw = () => renderer.render(scene, camera);
    controls.addEventListener('change', draw);
    const fit = () => {
      const { width, height } = holder.getBoundingClientRect();
      renderer.setSize(width, height, false);
      camera.aspect = width / height || 1;
      camera.updateProjectionMatrix();
      draw();
    };
    const sized = new ResizeObserver(fit);
    sized.observe(holder);
    const late = setTimeout(() => setSlow(true), 150);
    let gone = false;
    new GLTFLoader().load(
      modelUrl(name, version),
      ({ scene: model }) => {
        if (gone) return;
        scene.add(model);
        const size = new Box3().setFromObject(model).getSize(new Vector3());
        // Aimed a little below its middle, so it stands clear of the tools laid over the bottom.
        const middle = new Vector3(0, size.y * 0.4, 0);
        const reach = (Math.max(size.y, size.x) / 2 / Math.tan((camera.fov * Math.PI) / 360)) * 1.35;
        const home = { at: new Vector3(0, size.y * 0.45, reach), target: middle };
        controls.minDistance = size.y * 0.08;
        controls.maxDistance = reach * 3;
        view.current = { camera, controls, home, draw, scene, key, rim, size };
        camera.position.copy(home.at);
        controls.target.copy(middle);
        controls.update();
        clearTimeout(late);
        setState('ready');
        fit();
      },
      undefined,
      () => !gone && setState('failed'),
    );
    return () => {
      gone = true;
      clearTimeout(late);
      sized.disconnect();
      controls.dispose();
      light.dispose();
      scene.traverse((part) => {
        part.geometry?.dispose();
        for (const look of [part.material].flat().filter(Boolean)) {
          Object.values(look).forEach((value) => value?.isTexture && value.dispose());
          look.dispose();
        }
      });
      renderer.dispose();
      renderer.domElement.remove();
      view.current = null;
    };
  }, [name, version]);

  useEffect(() => {
    if (state !== 'ready') return;
    const { scene, key, rim, size, draw } = view.current;
    const chosen = LIGHTS[look];
    scene.environmentIntensity = chosen.room;
    for (const [light, [color, power, [x, y, z]]] of [
      [key, chosen.key],
      [rim, chosen.rim],
    ]) {
      light.color.set(color);
      light.intensity = power;
      light.position.set(x, y * (size.y / 2), z); // around the character, whatever its size
    }
    draw();
  }, [look, state]);

  const zoom = (by) => {
    const { camera, controls } = view.current;
    const away = camera.position.clone().sub(controls.target).multiplyScalar(by);
    const far = Math.min(controls.maxDistance, Math.max(controls.minDistance, away.length()));
    camera.position.copy(controls.target).add(away.setLength(far));
    controls.update();
  };
  const front = () => {
    const { camera, controls, home } = view.current;
    camera.position.copy(home.at);
    controls.target.copy(home.target);
    controls.update();
  };

  return (
    <div className="model-box">
      <div
        className="model-canvas"
        ref={box}
        role="img"
        aria-label={`${title} in 3D: drag to turn, Shift-drag to move, scroll to zoom`}
      />
      <p className="model-hint">Drag to turn · Shift-drag to move · scroll or pinch to zoom</p>
      {state !== 'ready' && (
        <p className="model-note">
          {state === 'failed' ? 'This character has no 3D view yet. Make it again to see it here.' : slow && 'Loading…'}
        </p>
      )}
      <div className="model-tools">
        <Button
          size="small"
          icon="minus"
          aria-label="Zoom out"
          disabled={state !== 'ready'}
          onClick={() => zoom(ZOOM)}
        />
        <Button
          size="small"
          icon="plus"
          aria-label="Zoom in"
          disabled={state !== 'ready'}
          onClick={() => zoom(1 / ZOOM)}
        />
        <Button size="small" disabled={state !== 'ready'} onClick={front}>
          Front
        </Button>
        <span className="spacer" />
        <Choices label="Light" value={look} options={LOOKS} onChange={setLook} />
      </div>
    </div>
  );
}
