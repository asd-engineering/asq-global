<template>
  <div
    v-if="blok"
    v-editable="blok"
    :class="blok.class"
    :style="useGetStyles(blok)"
  >
    <component
      :is="value.component"
      v-for="value in blok.body"
      :key="value._uid"
      :blok="value"
    ></component>
    <slot />
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { StoryblokType } from '@/StoryBlok/storyblok.types';
import { useGetStyles } from '@/util/globalHelpers';

export default defineComponent({
  props: {
    blok: {
      type: Object as () => StoryblokType,
      default: null
    }
  },
  setup() {
    return { useGetStyles };
  }
});
</script>
