export default {
  inserted(el: HTMLElement, binding: any): void {
    const callback: Function = binding.value;
    const options: { passive: boolean } = binding.options || {
      passive: true
    };

    window.addEventListener('resize', callback, options);
    /* eslint-disable-next-line */
    el._onResize = {
      callback,
      options
    };

    if (!binding.modifiers || !binding.modifiers.quiet) {
      callback();
    }
  },
  unbind(el: HTMLElement): void {
    if (!el._onResize) return;

    const { callback, options } = el._onResize;
    window.removeEventListener('resize', callback, options);
    /* eslint-disable-next-line */
    delete el._onResize;
  }
};
