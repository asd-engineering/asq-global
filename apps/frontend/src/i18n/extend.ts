import VueI18n from 'vue-i18n';

export default function extend(Vue: any): void {
  /*eslint no-prototype-builtins: "off"*/
  if (!Vue.prototype.hasOwnProperty('$i18n')) {
    Object.defineProperty(Vue.prototype, '$i18n', {
      get() {
        return this._i18n;
      }
    });
  }

  Vue.prototype.$t = function (
    key: VueI18n.Path,
    ...values: any
  ): VueI18n.TranslateResult {
    const i18n = this.$i18n;

    /* develblock:start */
    if (process.browser) {
      const phraseAppEnabled =
        localStorage.getItem('phrase_enabled') || 'false';

      if (phraseAppEnabled === 'true') {
        return '{{__phrase_' + `${key}` + '__}}';
      }
    }
    /* develblock:end */

    return i18n._t(key, i18n.locale, i18n._getMessages(), this, ...values);
  };
}
