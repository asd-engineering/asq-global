/* eslint-disable no-undef, no-restricted-globals */
// importScripts(
//   'https://runtime.imagekit.io/0gr1w07bzr6iu/v1/js/network-based-adaption.js?v=' +
//     new Date().getTime()
// );

// This is the code piece that GenerateSW mode can't provide for us.
// This code listens for the user's confirmation to update the app.
self.addEventListener('message', event => {
  console.log('service worker received an event:', event);
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});
// This adds the event listener fired by the Chrome when the PWA in getting installed on the user's device
// https://whatwebcando.today/articles/tracking-home-screen-visits-installations/
self.addEventListener('beforeinstallprompt', event => {
  console.log('service worker received an event:', event);
  // the event was fired, push the event to GTM analytics
  globalThis.$gtm.trackEvent({
    event: 'pwa_installation_prompt_shown',
    category: 'pwa',
    action: 'pwa_installation',
    noninteraction: true
  });
});
workbox.core.setCacheNameDetails({ prefix: 'asq' });

/**
 * The workboxSW.precacheAndRoute() method efficiently caches and responds to
 * requests for URLs in the manifest.
 * See https://goo.gl/S9QRab
 */
self.__precacheManifest = [].concat(self.__precacheManifest || []);
workbox.precaching.precacheAndRoute(self.__precacheManifest, {});
