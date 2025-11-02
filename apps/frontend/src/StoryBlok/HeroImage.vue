<template>
  <div
    v-editable="blok"
    class="heroImage"
    :style="{ width: `${imageWidth}px`, height: `${imageHeight}px` }"
  >
    <img
      ref="img"
      v-if="imgSrc"
      :src="imgSrc"
      loading="lazy"
      :alt="blok.imageAlt || 'Blog Article Image'"
      :title="blok.imageTitle || 'Blog Article Image Title'"
      :width="imageWidth"
    />
  </div>
</template>

<script lang="ts">
import {
  ref,
  defineComponent,
  onMounted,
  onUnmounted,
  computed,
  SetupContext
} from '@vue/composition-api';
import { StoryblokType } from '@/StoryBlok/storyblok.types';
import useImageResize, {
  UseImageResizeReturn
} from '@/shared/composables/useImageResize';
import { Nullable } from '@/typings/global';
import { applyCMSImageFilters } from '@/StoryBlok/helpers';

export default defineComponent({
  props: {
    blok: {
      type: Object as () => StoryblokType,
      default: null
    }
  },
  setup(props: any, __: SetupContext) {
    const img = ref<Nullable<HTMLImageElement>>(null);
    const { imageHeight, imageWidth, onScreenResize }: UseImageResizeReturn =
      useImageResize(img, {
        defaultHeight: props.blok.height || 500,
        defaultWidth: props.blok.width || 600,
        beginResizingAt: 1220,
        widthModificator: 70,
        resizeHeight: true
      });

    const imgSrc = computed<string>(() => {
      if (!props.blok.heroImage || !props.blok.heroImage.filename) {
        return '';
      }

      // https://www.storyblok.com/docs/Guides/how-to-resize-images
      return applyCMSImageFilters(
        props.blok.heroImage.filename,
        imageWidth.value
      );
    });

    onMounted(() => {
      window.addEventListener('resize', onScreenResize);
      onScreenResize();
    });

    onUnmounted(() => {
      window.removeEventListener('resize', onScreenResize);
    });

    return {
      imageHeight,
      imageWidth,
      img,
      imgSrc
    };
  }
});
</script>

<style lang="scss" scoped>
img {
  object-fit: contain;
}
</style>
