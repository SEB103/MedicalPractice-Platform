import js from '@eslint/js'
import ts from 'typescript-eslint'
import vue from 'eslint-plugin-vue'
import vueI18n from '@intlify/eslint-plugin-vue-i18n'
import globals from 'globals'
export default ts.config(
  { ignores: ['.quasar/**', 'dist/**', 'node_modules/**'] },
  js.configs.recommended,
  ...ts.configs.recommended,
  ...vue.configs['flat/essential'],
  { files: ['**/*.{ts,vue}'], languageOptions: { globals: { ...globals.browser, ...globals.node } } },
  { files: ['**/*.vue'], languageOptions: { parserOptions: { parser: ts.parser } } },
  // No interface text in templates: everything goes through $t('key') (ADR 0006, i18n/catalog).
  {
    files: ['src/**/*.vue'],
    plugins: { '@intlify/vue-i18n': vueI18n },
    settings: { 'vue-i18n': { localeDir: '../i18n/catalog/*.json', messageSyntaxVersion: '^11.0.0' } },
    rules: {
      '@intlify/vue-i18n/no-raw-text': [
        'error',
        {
          attributes: { '/.+/': ['label', 'title', 'aria-label', 'placeholder', 'hint', 'alt', 'caption', 'message'] },
          ignorePattern: '^[\\s\\-–—·:/|()+&…,.#%°*0-9]+$',
        },
      ],
    },
  },
)
