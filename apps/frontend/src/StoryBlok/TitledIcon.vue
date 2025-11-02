<template>
  <div v-editable="blok" class="storyblok-titled-icon">
    <span class="storyblok-titled-icon__title">
      {{ blok.icon_title }}
    </span>
    <div class="storyblok-titled-icon__icon">
      <img :src="blok.icon.filename" alt="" loading="lazy" />
    </div>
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

.storyblok-titled-icon {
  @include mixins.flex-column-center;
  margin: 10px 0;
  padding: 0 20px 0 0;
  height: 90px;
  &__title {
    @include mixins.font-16px-22lh-Medium;
    margin: 0 0 5px;
    color: var.$dark-1;
  }
  &__icon {
    height: 60px;
    img {
      height: 100%;
    }
  }
}
</style>
