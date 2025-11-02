import Vue from 'vue';

import moment from 'moment';

/**
 * Register Vue properties
 */
export const registerProperties = (): void => {
  Object.defineProperty(Vue.prototype, '$moment', { value: moment });
};
