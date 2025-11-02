<template>
  <storyblok v-if="blok" :blok="blok" class="page story-page" />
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

.story-page {
  display: flex;
  flex-wrap: wrap;
}
</style>
