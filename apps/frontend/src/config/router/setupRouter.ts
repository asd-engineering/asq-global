import Vue from 'vue';
import Router, { Route } from 'vue-router';
import qs from 'query-string';
import { routes } from '@/config/router/routes';
import { afterEachCallback } from '@/config/router/routerAfterEachCallback';
import { beforeEachCallback } from '@/config/router/routerBeforeEachCallback';
import { setupRedirectsWithEventBus } from '@/config/router/setupRedirectsWithEventBus';
import { setupSentry } from '@/config/loggers/setupSentry';

Vue.use(Router);

const isSentryEnabled = Number(process.env.VUE_APP_ENABLE_SENTRY_LOGS || 0);

/**
 * Setup Vue router
 */
export const setupRouter = <R extends Route>(): Router => {
  const _router: Router = new Router({
    mode: 'history',
    fallback: false,
    parseQuery: (data: string): string => {
      try {
        return qs.parse(data, {
          arrayFormat: 'bracket',
          parseBooleans: true,
          parseNumbers: !data.includes('token')
        });
      } catch (e) {
        console.log(e);
      }
    },
    stringifyQuery: (data: object): string => {
      try {
        const params: string = qs.stringify(data, {
          arrayFormat: 'bracket',
          skipNull: true,
          parseBooleans: true,
          parseNumbers: true
        });
        return params && `?${params}`;
      } catch (e) {
        console.log(e);
      }
    },
    scrollBehavior: (to: R, from: R): boolean | object => {
      if (to.meta.savePosition) return false;
      return { y: 0 };
    },
    routes
  });

  if (isSentryEnabled) {
    setupSentry(_router);
  }
  setupRedirectsWithEventBus(_router);

  // refresh the page if chunk loading failed
  _router.onError((error: any): void => {
    if (/loading chunk \d* failed./i.test(error.message)) {
      window.location.reload();
    }
  });

  _router.afterEach((to: R, from: R): void => {
    afterEachCallback(to, from);
  });

  _router.beforeEach((to: R, from: R, next: R): void => {
    beforeEachCallback(to, from, next);
  });

  return _router;
};
