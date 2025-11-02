import Vue, { ComponentOptions } from 'vue';

export interface IVueMatchMedia {
  phone: boolean;
  tablet: boolean;
  desktop: boolean;
  all: string[];
}

declare module 'vue/types/vue' {
  interface Vue {
    $mq: {
      mini: boolean
      phone: boolean,
      tablet: boolean,
      desktop: boolean,
      all: string[]
    }
  }
}

declare module 'vue/types/options' {
  interface ComponentOptions<V extends Vue> {
    mq?: {
      mini: string
      phone: string,
      tablet: string,
      desktop: string
    }
  }
}
