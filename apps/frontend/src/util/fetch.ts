const processes = new Set();

class Loader {
  get loadingState() {
    return globalThis.$store.getters['loader/loadingState'];
  }
  set loadingState(state) {
    globalThis.$store.dispatch('loader/setLoaderState', state);
  }
}

const loader = new Loader();

const TIMEOUT = 300;

if (process.browser) {
  window.fetch = (function (origFetch) {
    return function myFetch(req) {
      // eslint-disable-next-line
      const process = origFetch.apply(this, arguments);

      let processed = false;

      processes.add(process);
      setTimeout(() => {
        if (processes.has(process)) {
          loader.loadingState = 1;
          processed = true;
        }
      }, TIMEOUT);

      process
        .then(() => {
          if (processed)
            setTimeout(() => {
              loader.loadingState = -1;
            }, 500);
          processes.delete(process);
        })
        .catch(() => {
          if (processed)
            setTimeout(() => {
              loader.loadingState = -1;
            }, 500);
          processes.delete(process);
        });

      return process; // or return the result of the `then` call
    };
  })(window.fetch);
}
