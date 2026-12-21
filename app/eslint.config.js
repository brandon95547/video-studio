import js from '@eslint/js';
import reactHooks from 'eslint-plugin-react-hooks';
import globals from 'globals';

// Features may import shared code, never each other; shared code never imports a feature.
// A file in a feature's subfolder (project/panels/) climbs one more ../ to leave the feature.
const featureBoundaries = ['home', 'project', 'library'].flatMap((feature) =>
  [0, 1, 2].map((depth) => ({
    files: [`src/features/${feature}/${'*/'.repeat(depth)}*.{js,jsx}`],
    rules: {
      'no-restricted-imports': [
        'error',
        {
          patterns: [
            {
              regex: `^(\\.\\./){${depth + 1}}(?!\\.\\./)(?!${feature}/)`,
              message: 'A feature never imports another feature; move shared code to src/shared/.',
            },
          ],
        },
      ],
    },
  })),
);

export default [
  { ignores: ['dist/', 'node_modules/'] },
  js.configs.recommended,
  {
    files: ['src/**/*.{js,jsx}'],
    languageOptions: { globals: globals.browser, parserOptions: { ecmaFeatures: { jsx: true } } },
    plugins: { 'react-hooks': reactHooks },
    rules: {
      ...reactHooks.configs.recommended.rules,
      // JSX names count as uses.
      'no-unused-vars': ['error', { varsIgnorePattern: '^[A-Z]' }],
    },
  },
  ...featureBoundaries,
  {
    files: ['src/shared/**'],
    rules: {
      'no-restricted-imports': [
        'error',
        { patterns: [{ group: ['**/features/**'], message: 'Shared code never imports a feature.' }] },
      ],
    },
  },
];
