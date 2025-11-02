import { Store } from '@/typings/general';

enum LOADER_ACTIONS {
  SET_LOADER_STATE = 'SET_LOADER_STATE'
}

const loaderStore: Store = {
  namespaced: true,
  state: () => ({
    loadingState: 0
  }),
  mutations: {
    [LOADER_ACTIONS.SET_LOADER_STATE]: (state, loadingState) => {
      state.loadingState = state.loadingState + loadingState;
    }
  },
  actions: {
    setLoaderState: async ({ commit }, payload) => {
      commit(LOADER_ACTIONS.SET_LOADER_STATE, payload);
    }
  },
  getters: {
    loadingState: state => !!state.loadingState
  }
};

export default loaderStore;
