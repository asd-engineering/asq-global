<template>
  <div v-editable="blok" class="storyblok-slider">
    <HomeCarousel :articles="blok.slides" />
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { StoryblokType } from '@/StoryBlok/storyblok.types';
import HomeCarousel from '@/Home/components/HomeCarousel.vue';

export default defineComponent({
  components: {
    HomeCarousel
  },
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
</style>
