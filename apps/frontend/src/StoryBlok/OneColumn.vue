<template>
  <div v-editable="blok" class="storyblok-one-column">
    <component
      :is="value.component"
      v-for="value in blok.elements"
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
@use 'src/shared/scss/base/var';

.storyblok-one-column {
  width: 100%;
  padding: 24px;
  flex-wrap: wrap;
  flex-direction: column;
  @media #{var.$small} {
    justify-content: center;
    padding: 0;
  }
  > div {
    display: flex;
  }

  a {
    color: var.$blue-1 !important;
    text-decoration: none;
    cursor: pointer;
  }
}
</style>
