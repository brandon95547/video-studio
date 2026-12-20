/** What a character can be made of. The server checks the same names (library.py). */
export const HAIR = [
  ['short', 'Short'],
  ['long', 'Long'],
  ['bun', 'Bun'],
  ['curly', 'Curly'],
  ['mohawk', 'Mohawk'],
  ['none', 'None'],
];
export const EARS = [
  ['human', 'Human'],
  ['cat', 'Cat'],
  ['bear', 'Bear'],
  ['bunny', 'Bunny'],
];
export const EXTRAS = [
  ['glasses', 'Glasses'],
  ['cap', 'Cap'],
  ['headphones', 'Headphones'],
  ['beard', 'Beard'],
];
export const SIZES = [
  ['height', 'Height', 0.6, 1.2],
  ['build', 'Build', 0.8, 1.3],
  ['headSize', 'Head', 0.8, 1.25],
  ['eyeSize', 'Eyes', 0.7, 1.4],
];
export const COLORS = [
  ['skin', 'Skin or fur'],
  ['hair', 'Hair'],
  ['eyes', 'Eyes'],
  ['top', 'Top'],
  ['bottom', 'Pants'],
  ['shoes', 'Shoes and hat'],
];

/** How a character looks as a real person. The server checks the same names (people.py). */
export const PERSON = [
  [
    'body',
    'Body',
    [
      ['woman', 'Woman'],
      ['man', 'Man'],
    ],
  ],
  [
    'features',
    'Features',
    [
      ['african', 'African'],
      ['asian', 'Asian'],
      ['european', 'European'],
      ['mixed', 'Mixed'],
    ],
  ],
  [
    'age',
    'Age',
    [
      ['young', 'Young'],
      ['middle', 'Middle-aged'],
      ['older', 'Older'],
    ],
  ],
  [
    'hair',
    'Hair',
    [
      ['short', 'Short'],
      ['cropped', 'Cropped'],
      ['swept', 'Swept back'],
      ['afro', 'Afro'],
      ['bob', 'Bob'],
      ['long', 'Long'],
      ['ponytail', 'Ponytail'],
      ['braid', 'Braid'],
      ['none', 'None'],
    ],
  ],
  [
    'outfit',
    'Outfit',
    [
      ['tee', 'T-shirt and jeans'],
      ['sweater', 'Sweater'],
      ['shirt', 'Shirt'],
      ['jacket', 'Jacket'],
      ['suit', 'Suit'],
    ],
  ],
];
const SAME_HAIR = { short: 'swept', long: 'long', bun: 'ponytail', curly: 'afro', mohawk: 'swept', none: 'none' };

/** The person a character is: what its file says, and the same guess the server makes for the rest. */
export function personOf(character) {
  const long = ['long', 'bun'].includes(character.hair);
  return {
    body: long ? 'woman' : 'man',
    features: 'mixed',
    age: 'young',
    hair: SAME_HAIR[character.hair ?? 'short'],
    outfit: 'tee',
    ...character.person,
  };
}

const SKINS = ['#f3d9cf', '#e0ac8a', '#c98a62', '#a9744a', '#8a5a3c', '#5d3a28'];
const FURS = ['#8d7bd8', '#7fb7a3', '#e8a15c', '#9aa5b5', '#d98cb3', '#f1ead9'];
const HAIRS = ['#2b1b14', '#4c2c17', '#6b2a17', '#e08b3e', '#e8cf8a', '#3b2f66', '#c9c9cf'];
const CLOTHES = ['#1f8a8c', '#e2674a', '#f2c14e', '#4fa3d9', '#b23a3a', '#5b8c4a', '#35506b', '#e0567f', '#f0efe9'];
const EYES = ['#5a3a22', '#3f6b4a', '#2e4a63', '#6b4a8a', '#3f9b6a'];

/** A new look at random, from colors that suit each part. The name and description stay. */
export function surprise(character, random = Math.random) {
  const any = (list) => list[Math.floor(random() * list.length)];
  const size = ([key, , low, high]) => {
    const middle = (low + high) / 2;
    return [key, Number((middle + ((random() + random() - 1) * (high - low)) / 2).toFixed(2))];
  };
  const ears = any(EARS)[0];
  const human = ears === 'human';
  return {
    ...character,
    ...Object.fromEntries(SIZES.map(size)),
    ears,
    hair: human ? any(HAIR)[0] : any(['none', 'none', 'short', 'bun', 'mohawk']),
    extras: EXTRAS.map(([key]) => key).filter(() => random() < 0.22),
    colors: {
      skin: any(human ? SKINS : FURS),
      hair: any(HAIRS),
      eyes: any(EYES),
      top: any(CLOTHES),
      bottom: any(CLOTHES),
      shoes: any(CLOTHES),
    },
  };
}
