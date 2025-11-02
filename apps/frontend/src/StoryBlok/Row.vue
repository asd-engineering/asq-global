<template>
  <storyblok v-if="blok" :blok="blok" class="storyblok-row" />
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
@use 'src/shared/scss/base/var';

.storyblok-row {
  height: 100%;
  display: flex;

  @media #{var.$small} {
    flex-direction: column;
  }

  &.footer-row {
    flex-wrap: wrap;
    justify-content: center;
    > div {
      margin-bottom: 10px;
      @media #{var.$small} {
        margin-bottom: 15px;
      }
    }
  }
}
</style>
