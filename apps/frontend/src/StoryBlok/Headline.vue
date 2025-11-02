<template>
  <storyblok v-if="blok" :blok="blok" class="headline">
    <component :is="tag" v-if="tag">{{ blok.headline }} </component>
    <h1 v-else>{{ blok.headline }}</h1>
  </storyblok>
</template>

<script lang="ts">
import { defineComponent, computed } from '@vue/composition-api';
import { StoryblokType } from '@/StoryBlok/storyblok.types';

export default defineComponent({
  props: {
    blok: {
      type: Object as () => StoryblokType,
      default: null
    }
  },
  setup(props) {
    return {
      tag: computed(() => props.blok.tag)
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.headline {
  text-align: center;
  margin-bottom: 50px;
  width: 100%;
  text-transform: uppercase;
  margin-top: 40px;

  @media #{var.$small} {
    margin-bottom: 15px;
  }
}
</style>
