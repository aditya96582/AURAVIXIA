/** @type {import('next-i18next').UserConfig} */
module.exports = {
  i18n: {
    defaultLocale: 'en',
    locales: ['en', 'hi', 'ta', 'te', 'bn'],
    localeDetection: false,
  },
  fallbackLng: {
    default: ['en'],
  },
  debug: process.env.NODE_ENV === 'development',
  reloadOnPrerender: process.env.NODE_ENV === 'development',
  
  // Medical app specific settings
  ns: ['common', 'medical', 'therapy', 'safety'],
  defaultNS: 'common',
  
  // Strict mode for medical compliance
  strictMode: true,
  
  // Custom interpolation for medical terms
  interpolation: {
    escapeValue: false,
  },
}