import { RouteConfig, Route } from 'vue-router';
import VueRouter from 'vue-router';
import { Store } from 'vuex';
import VueI18n from 'vue-i18n'

interface RouteMeta extends Record<string | number | symbol, any> {
  center?: boolean;
  embed?: boolean;
  fullHeight?: boolean;
  fullWidth?: boolean;
  hideHeader?: boolean;
  maxWidthContainer?: boolean;
  mobileFullWidth?: boolean;
  noFooter?: boolean;
  noFrame?: boolean;
  noPadding?: boolean;
  savePosition?: boolean;
}
interface ExtendedRoute extends Route {
  meta?: RouteMeta;
}

declare module '@vue/composition-api' {
    interface SetupContext {
        $routes?: RouteConfig[];
        $router?: VueRouter;
        $route: ExtendedRoute;
        $store?: Store<any>;
        $i18n?: VueI18n.MessageContext;
        $moment?: any; // Moment has bad typing support
    }
  }
