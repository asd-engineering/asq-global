<template>
  <div v-editable="blok" class="teaser">
    {{ blok.headline }}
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
<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
.teaser {
  padding: 10px;
  @include mixins.font-16px-22lh-Regular;
  text-align: justify;
}
</style>
