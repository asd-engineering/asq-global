import { RouteConfig } from 'vue-router';
import VueI18n from 'vue-i18n';

type ActionContext<T> = {
  commit: (mutationName: string, payload: any) => void;
  state: T;
};

export type Store<T = any> = {
  namespaced?: boolean;
  state: () => T;
  mutations: {
    [key: string]: (state: T, payload: any) => void;
  };
  actions: {
    [key: string]: ({ commit, state }: ActionContext<T>, payload: any) => void;
  };
  getters: { [key: string]: (state: T) => void };
};

/** Types for a abstract module */
export type Module = {
  routes?: RouteConfig[];
  store?: Store;
};

export type FormValidationRulesType = {
  validation: string,
  field?: string,
  value?: any,
  i18code: string
};

export type Translation = string | VueI18n.TranslateResult;
export type SlotsType = {
  slotFrom: number | null;
  slotTo: number | null;
};
