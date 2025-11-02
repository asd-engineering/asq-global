<template>
  <div
    class="thumbnail-image"
    :style="{
      width: `${width}px`,
      height: `${height}px`,
      'background-image': imageUrl
    }"
  >
    <img v-if="!url" src="/img/common/loading.svg" alt="loading" />
  </div>
</template>

<script lang="ts">
import { getImageById } from '@/shared/api-modules/application.api';
import {
  defineComponent,
  ref,
  computed,
  onMounted
} from '@vue/composition-api';

export default defineComponent({
  props: {
    imageId: {
      type: Number,
      default: 0
    },
    width: {
      type: Number,
      default: 0
    },
    height: {
      type: Number,
      default: 0
    }
  },
  setup(props) {
    const url = ref<string>('');
    const imageUrl = computed(() => `url(${url.value})`);

    async function loadImage() {
      if (props.imageId) {
        const image = await getImageById(
          props.imageId,
          props.width,
          props.height
        );
        url.value = image.url;
      }
    }

    onMounted(() => {
      loadImage();
    });

    return {
      imageUrl,
      url
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.thumbnail-image {
  background-size: cover;
  background-position: center center;
  @include mixins.flex-center;
}
</style>
