import ScrollTo from 'vue-scrollto';

declare module 'vue/types/vue' {
  interface Vue {
    $scrollTo: ScrollTo
  }
}
