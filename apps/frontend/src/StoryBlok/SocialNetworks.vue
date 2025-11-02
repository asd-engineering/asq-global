<template>
  <div
    v-if="blok"
    class="social-networks"
    :class="blok.class"
    :style="useGetStyles(blok)"
  >
    <div
      v-for="item in blok.body"
      :key="item._uid"
      class="social-networks__item"
    >
      <a ref="noopener" :href="item.link" target="_blank">
        <img
          :src="`https://media.asq.global/gallery/assets/common/${item.network}.png?tr=w-38,h-38`"
          :alt="item.network"
          class="social-networks__icon"
          loading="lazy"
        />
      </a>
    </div>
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

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.social-networks {
  padding: 15px;
  display: flex;
  align-items: center;
  &__item {
    flex: 1;
    &:hover {
      .social-networks__icon {
        box-shadow: var.$shadow-blue-3;
      }
    }
  }

  &__icon {
    width: 50px;
    transition: 0.4s ease-in-out;
  }
}
</style>
