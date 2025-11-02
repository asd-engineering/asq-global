<template>
  <storyblok v-if="blok" :blok="blok" class="storyblok-richtext">
    <VRuntimeTemplate :template="doc" />
  </storyblok>
</template>

<script lang="ts">
import { defineComponent, ref } from '@vue/composition-api';
import { rtResolver } from '@/util/storyblok';
import VRuntimeTemplate from 'v-runtime-template';
import StoryblokClient from 'storyblok-js-client';
import { STORYBLOK_PUBLIC_KEY } from '@/App.vue';
import { StoryblokType } from '@/StoryBlok/storyblok.types';

let storyapi = new StoryblokClient({
  accessToken: STORYBLOK_PUBLIC_KEY
});

export default defineComponent({
  components: {
    VRuntimeTemplate
  },
  props: {
    blok: {
      type: Object as () => StoryblokType,
      default: null
    }
  },
  setup(props) {
    storyapi.setComponentResolver((component, blok) => {
      return `<component :blok='${JSON.stringify(
        blok
      )}' :is='"${component}"'></component>`;
    });
    const doc = ref<string>(`<div>${rtResolver.render(props.blok.body)}</div>`);
    return {
      doc
    };
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.storyblok-richtext {
  .text-center {
    display: block;
    text-align: center;
  }
  .align-left {
    display: block;
    text-align: left;
  }
  .align-right {
    display: block;
    text-align: right;
  }
  .mt-30 {
    padding-top: 30px;
  }
  .mb-30 {
    display: block;
    margin-bottom: 30px;
  }
  .grey {
    opacity: 0.7;
  }
  blockquote {
    margin: 0;
    p,
    h1,
    h2,
    h3,
    h4 {
      padding: 15px;
      background: var.$white;
      border-radius: 5px;
      &:before {
        content: '\201C';
      }
      &:after {
        content: '\201D';
      }
    }
  }
  .center-mtb-30 {
    display: block;
    text-align: center;
    margin: 30px auto;
  }
  a {
    position: relative;
  }
  a::after {
    content: '';
    position: absolute;
    bottom: -5px;
    left: 0;
    width: 100%;
    height: 0.2em;
    background-color: var.$blue-1;
    opacity: 0;
    transition: opacity 300ms, transform 300ms;
  }
  a:hover::after,
  a:focus::after {
    opacity: 1;
    transform: translate3d(0, 0.2em, 0);
  }
  p {
    @include mixins.font-14px-20lh-Regular;
  }
}
</style>
