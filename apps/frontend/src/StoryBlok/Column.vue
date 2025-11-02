<template>
  <storyblok v-if="blok" :blok="blok" class="storyblok-column" />
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { StoryblokType } from '@/StoryBlok/storyblok.types';

export default defineComponent({
  props: {
    blok: {
      type: Object as () => StoryblokType,
      default: () => null
    }
  }
});
</script>
<style lang="scss">
@use 'src/shared/scss/base/var';

.storyblok-column {
  width: 204px;
  min-height: 115px;
  display: flex;
  flex-direction: column;

  @media #{var.$small} {
    min-height: auto !important;
    width: 100% !important;
    text-align: center;
  }

  a {
    color: var.$blue-1 !important;
    text-decoration: none;
    cursor: pointer;
  }

  ul,
  ol > li {
    margin-left: 2em;
  }
}
</style>
