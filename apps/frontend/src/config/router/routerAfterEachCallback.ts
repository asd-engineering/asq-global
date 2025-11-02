import { Route } from 'vue-router';
import Vue from 'vue';

export const afterEachCallback = (to: Route, from: Route): void => {
  return Vue.nextTick((): void => {
    let lastPage: boolean = false;

    // Triggers on page changes and on homepage entrances
    if (
      (to.path !== from.path && to.name !== 'main') ||
      (to.name === 'main' && from.name === 'main')
    ) {
      try {
        let sentView: boolean = false;
        setTimeout(function (): void {
          if (location.href !== lastPage && !sentView) {
            globalThis.$gtm.trackView(document.title, location.href);
            lastPage = location.href;
            sentView = true;
          }
        }, 750);

        //@todo: implement event tracking here to track pages using the default system title
      } catch (e) {
        console.error('Page view error');
        console.error(e);
      }
    }
  });
};
