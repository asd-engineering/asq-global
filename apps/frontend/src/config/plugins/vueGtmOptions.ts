let GTM_ENABLED;
let GTM_DEBUG;
let GTM_LOAD;

if (
  window.location.hostname === 'asq.global' &&
  window.location.protocol === 'https:'
) {
  // We are live, all features enabled, debugging disabled.
  GTM_ENABLED = true;
  GTM_DEBUG = false;
  GTM_LOAD = true;
} else if (window.location.hostname === 'dev.asq.global') {
  // Testing, data is sent and debug is on.
  GTM_ENABLED = true;
  GTM_DEBUG = true;
  GTM_LOAD = true;
} else if (
  window.location.hostname === 'localhost' &&
  parseInt(window.location.port, 10) > 1000
) {
  // We are developing - No GTM is loaded, though you will see debug info, but no data will be sent.
  GTM_ENABLED = true;
  GTM_DEBUG = true;
  GTM_LOAD = false;
} else {
  // We are something else - nothing wll happen.
  GTM_ENABLED = false;
  GTM_DEBUG = false;
  GTM_LOAD = false;
}

export default {
  id: 'GTM-WKMN2T6',
  defer: false,
  compatibility: true,
  vueRouter: false,
  enabled: GTM_ENABLED, // defaults to true. Plugin can be disabled by setting this to false for Ex: enabled: !!GDPR_Cookie (optional)
  debug: GTM_DEBUG, // Whether display console logs debugs (optional)
  loadScript: GTM_LOAD, // Whether to load the GTM Script (Helpful if you are including GTM manually, but need the dataLayer functionality in your components) (optional)
  trackOnNextTick: false // Whether call trackView in Vue.nextTick
};
