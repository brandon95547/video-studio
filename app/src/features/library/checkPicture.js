// What can be told about a picture before it is sent to be made into a character. The server checks again.

const TYPES = ['image/png', 'image/jpeg', 'image/webp'];
export const ACCEPT = TYPES.join(',');
const LARGEST_MB = 25; // as the server's MAX_PICTURE_MB
const SMALLEST = 128; // pixels on the shorter side, as figures.keep_picture
const SHARP = 512; // under this the front of the figure looks soft
const LOOKED_AT = 128; // pixels on the longer side: enough to count what is in the picture

/** Why a file can't be sent at all, or ''. */
export function fileProblem({ type, size }) {
  if (!TYPES.includes(type)) return 'That isn’t a PNG, JPEG or WebP picture.';
  if (size > LARGEST_MB * 1_000_000) return `That file is over ${LARGEST_MB} MB. Use a smaller one.`;
  return '';
}

/**
 * How many separate things stand out in a small copy of a picture (rgba: its pixels). null when the background
 * is busy, so nothing can be said. Things that touch count as one.
 */
export function countSubjects(rgba, width, height) {
  const edge = [];
  for (let x = 0; x < width; x++) edge.push(x, (height - 1) * width + x);
  for (let y = 1; y < height - 1; y++) edge.push(y * width, y * width + width - 1);

  let stands; // whether the pixel at i is part of something, not the background
  if (edge.filter((i) => rgba[i * 4 + 3] < 128).length > edge.length / 2) {
    stands = (i) => rgba[i * 4 + 3] >= 128;
  } else {
    const middle = [0, 1, 2].map((c) => edge.map((i) => rgba[i * 4 + c]).sort((a, b) => a - b)[edge.length >> 1]);
    const off = (i) => Math.max(...middle.map((v, c) => Math.abs(rgba[i * 4 + c] - v)));
    if (edge.filter((i) => off(i) <= 32).length < edge.length * 0.75) return null;
    stands = (i) => off(i) > 40;
  }

  const seen = new Uint8Array(width * height);
  const sizes = [];
  for (let first = 0; first < width * height; first++) {
    if (seen[first] || !stands(first)) continue;
    seen[first] = 1;
    const next = [first];
    let size = 0;
    while (next.length) {
      const i = next.pop();
      size++;
      const x = i % width;
      const y = (i - x) / width;
      // A gap of one pixel is bridged, so a thin line broken by the shrinking stays whole.
      for (let ny = Math.max(0, y - 2); ny <= Math.min(height - 1, y + 2); ny++) {
        for (let nx = Math.max(0, x - 2); nx <= Math.min(width - 1, x + 2); nx++) {
          const n = ny * width + nx;
          if (!seen[n] && stands(n)) {
            seen[n] = 1;
            next.push(n);
          }
        }
      }
    }
    sizes.push(size);
  }
  // Specks, lettering and small things beside the subject don't count.
  const enough = Math.max(width * height * 0.01, Math.max(0, ...sizes) * 0.25);
  return sizes.filter((size) => size >= enough).length;
}

/** What is worth saying about a picture that can be sent, as sentences. */
export function doubts(width, height, subjects) {
  const found = [];
  if (Math.min(width, height) < SHARP)
    found.push(`It’s small, so the character may look soft. ${SHARP} pixels or more is best.`);
  if (subjects > 1) found.push('There seems to be more than one thing in it. Use a picture of one figure on its own.');
  if (subjects === 0) found.push('Nothing stands out from the background.');
  return found;
}

/** Looks at a chosen file in the browser: { problem } stops it being sent, { warnings } only tell. */
export async function checkPicture(file) {
  const problem = fileProblem(file);
  if (problem) return { problem, warnings: [] };
  let image;
  try {
    image = await createImageBitmap(file);
  } catch {
    return { problem: 'That file can’t be read as a picture. Try another one.', warnings: [] };
  }
  const { width, height } = image;
  if (Math.min(width, height) < SMALLEST) {
    image.close();
    return { problem: `That picture is too small. It needs at least ${SMALLEST} pixels each way.`, warnings: [] };
  }
  const scale = LOOKED_AT / Math.max(width, height);
  const canvas = document.createElement('canvas');
  canvas.width = Math.max(1, Math.round(width * scale));
  canvas.height = Math.max(1, Math.round(height * scale));
  const context = canvas.getContext('2d', { willReadFrequently: true });
  context.drawImage(image, 0, 0, canvas.width, canvas.height);
  image.close();
  const { data } = context.getImageData(0, 0, canvas.width, canvas.height);
  return { problem: '', warnings: doubts(width, height, countSubjects(data, canvas.width, canvas.height)) };
}
