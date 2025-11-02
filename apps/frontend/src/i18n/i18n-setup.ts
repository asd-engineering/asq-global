//i18n-setup.js
import Vue from 'vue';
import VueI18n from 'vue-i18n';
import extend from '@/i18n/extend';
import { Nullable } from '@/typings/global';

Vue.use(VueI18n); // Todo: Move to app.use in main file after vue compat:3

const loadLocaleMessages = (): Record<string, object> => {
  const locales = require.context(
    '../locales/',
    true,
    /[A-Za-z0-9-_,\s]+\.json$/i
  );

  const messages: Record<string, object> = {};
  locales.keys().forEach((key: string): void => {
    const matched: Nullable<RegExpMatchArray> =
      key.match(/([A-Za-z0-9-_]+)\./i);
    if (matched && matched.length > 1) {
      const locale: string = matched[1];
      messages[locale] = messages[locale]
        ? Object.assign(messages[locale], locales(key))
        : locales(key);
    }
  });

  return messages;
};

const i18n: VueI18n = new VueI18n({
  locale: process.env.DEFAULT_LOCALE || 'nl',
  fallbackLocale: process.env.FALLBACK_LOCALE || 'nl',
  messages: loadLocaleMessages() as any
});

/* develblock:start */
extend(Vue);
/* develblock:end */

export default i18n;
