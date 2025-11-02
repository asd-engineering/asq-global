<template>
  <div v-editable="blok" class="storyblok-home-how-to">
    <HomeHowTo :value="blok" @input="$emit('input', $event.target.value)" />
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import HomeHowTo from '@/Home/HomeHowTo.vue';
import { StoryblokType } from '@/StoryBlok/storyblok.types';

export default defineComponent({
  components: {
    HomeHowTo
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
