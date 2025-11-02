<template>
  <div>
    <p class="storyblok-navigation-title">{{ blok.title }}</p>
    <storyblok v-if="blok" :blok="blok" class="storyblok-navigation" />
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { StoryblokType } from '@/StoryBlok/storyblok.types';

export default defineComponent({
  props: {
    blok: {
      type: Object as () => StoryblokType,
      default: null
    }
  }
});
</script>
<style lang="scss">
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.storyblok-navigation-title {
  color: var.$white;
  font-size: 12px;
  line-height: 13px;
  letter-spacing: 0.03em;
  margin-bottom: 20px;
  text-transform: uppercase;

  @media #{var.$small} {
    margin-bottom: 15px;

    &:empty {
      display: none !important;
    }
  }
}

.footer-row storyblok-nav-item a {
  color: var.$white;
}

.storyblok-navigation {
  display: flex;
  flex-direction: column;

  @media #{var.$small} {
    justify-content: center;
    align-items: center;
  }

  &.social-media {
    flex-direction: row;
    img {
      border-radius: 50%;
      transition: 0.4s ease-in-out;
      -webkit-filter: grayscale(100%);
      -moz-filter: grayscale(100%);
      -o-filter: grayscale(100%);
      -ms-filter: grayscale(100%);
      filter: grayscale(100%);
      opacity: 0.8;

      @media #{var.$small} {
        box-shadow: var.$shadow-dark-2;
        border-radius: 5px;
        filter: grayscale(0%);
        opacity: 1;
      }

      &:hover {
        box-shadow: var.$shadow-dark-2;
        border-radius: 5px;
        filter: grayscale(0%);
        opacity: 1;
      }
    }
  }
}
</style>
