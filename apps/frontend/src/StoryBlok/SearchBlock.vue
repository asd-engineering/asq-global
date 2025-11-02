<template>
  <div v-editable="blok" class="storyblok-search-block">
    <HomeHero
      :blok="blok"
      @structured-data-ready="$emit('structured-data-ready', $event)"
    />
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { StoryblokType } from '@/StoryBlok/storyblok.types';
import HomeHero from '@/Home/HomeHero.vue';

export default defineComponent({
  components: {
    HomeHero
  },
  props: {
    blok: {
      type: Object as () => StoryblokType,
      default: () => {}
    }
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
</style>
