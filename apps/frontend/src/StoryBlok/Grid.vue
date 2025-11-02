<template>
  <div v-editable="blok" class="util__flex storyblok-grid">
    <component
      :is="value.component"
      v-for="value in blok.columns"
      :key="value._uid"
      :blok="value"
    ></component>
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

.util__flex {
  &.storyblok-grid {
    display: flex;
    width: 100%;
    flex-wrap: wrap;
    justify-content: space-around;

    > div {
      flex: 1;
      display: flex;
      justify-content: center;
      align-items: center;
    }

    .storyblok-column {
      @media #{var.$small} {
        text-align: justify;
        width: 100% !important;
      }
    }
  }
}
</style>
