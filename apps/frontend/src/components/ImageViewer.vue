<template>
  <div ref="wrapper" class="image-viewer">
    <div class="slides-fraction">
      <span class="current">{{ selectedImage + 1 }}</span>
      <span class="separator">/</span>
      <span class="total">{{ images.length }}</span>
    </div>
    <button class="close" @click.stop="onEscape">
      <i class="fa-solid fa-xmark fa-lg" />
    </button>
    <div
      v-shortkey.once="['esc']"
      class="image-viewer-content"
      @shortkey="onEscape"
    >
      <div class="image-viewer-content-space">
        <div
          v-if="selectedImage + 1 !== 1"
          v-shortkey.once="['arrowleft']"
          class="image-viewer-navigator prev"
          @click.stop="onPrev"
          @shortkey="onPrev"
        >
          <i class="fa-solid fa-arrow-left fa-lg" />
        </div>
        <div
          class="image-viewer-content-list"
          :style="{ transform: `translateX(-${selectedImage * 100}%)` }"
        >
          <div
            v-for="(image, key) in images"
            :key="key"
            class="image-viewer-content-current"
          >
            <img
              ref="imageRef"
              :src="optimizeImage(`${image.image_url}?tr=w-859`)"
              loading="lazy"
              alt="Space image"
              @click.stop
            />
          </div>
        </div>
        <div
          v-if="selectedImage + 1 !== images.length"
          v-shortkey.once="['arrowright']"
          class="image-viewer-navigator next"
          @click.stop="onNext"
          @shortkey="onNext"
        >
          <i class="fa-solid fa-arrow-right fa-lg" />
        </div>
      </div>
      <div class="image-viewer-content-thumbnails">
        <img
          v-for="(image, index) in images"
          :key="index"
          :src="optimizeImage(`${image.image_url}?tr=w-190`)"
          :class="{ inactive: selectedImage !== index }"
          loading="lazy"
          alt="Space image"
          @click.stop="onClickThumbnail(index)"
        />
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref, SetupContext } from '@vue/composition-api';
import { Image } from '@/generated-types/graphql.types';
import { optimizeImage } from '@/util/globalHelpers';
import { Nullable } from '@/typings/global';

export default defineComponent({
  props: {
    images: {
      type: Array as () => Pick<Image, 'image_url'>[],
      default: () => []
    },
    selectedImageIndex: {
      type: Number,
      default: 0
    }
  },
  setup(props: any, context: SetupContext) {
    const { emit } = context;
    const selectedImage = ref<Nullable<number>>(props.selectedImageIndex || 0);
    const wrapper = ref(null) as any;

    const onPrev = (): void => {
      if (props.images && props.images.length > 0) {
        selectedImage.value =
          (selectedImage.value - 1 + props.images.length) % props.images.length;
      }
    };

    const onNext = (e): void => {
      if (props.images && props.images.length > 0) {
        selectedImage.value = (selectedImage.value + 1) % props.images.length;
      }
    };

    const onClickThumbnail = (index: number): void => {
      selectedImage.value = index;
    };

    const onEscape = (): void => {
      emit('close');
    };

    return {
      selectedImage,
      wrapper,
      onClickThumbnail,
      onEscape,
      onNext,
      onPrev,
      optimizeImage
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.image-viewer {
  @include mixins.flex-center;
  background-color: rgba(var.$dark-1, 0.85);
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  z-index: 10;

  .slides-fraction {
    position: absolute;
    top: 34px;
    left: 60px;
    z-index: 20;
    padding: 0.2em 1em;
    border: var.$border-1-dark-3;
    border-radius: 2em;
    background: hsla(0, 0%, 100%, 0.2);
    color: var.$white;
    @media #{var.$small-s} {
      left: 8px;
    }
  }

  .close {
    padding: 0;
    border: 0;
    position: absolute;
    top: 25px;
    right: 60px;
    cursor: pointer;
    width: 42px;
    height: 42px;
    justify-content: center;
    background-color: rgba(0, 0, 0, 0.4);
    font-size: 21px;
    z-index: 20;
    border-radius: 8px;
    transition: transform 0.3s;

    &:hover {
      transform: scale(1.1);
    }
    &:active {
      transform: scale(0.98);
    }
    @media #{var.$small-s} {
      right: 8px;
    }
    i {
      color: var.$white;
    }
  }

  &-content {
    @include mixins.flex-column-center;
    &-list {
      width: 100%;
      height: 44vw;
      display: flex;
      transition: all 0.4s;
    }
    &-current {
      width: 100%;
      overflow: hidden;
      display: flex;
      justify-content: center;
      align-items: center;
      flex-basis: 100%;
      flex-shrink: 0;
      img {
        margin: auto;
        width: 860px;
        height: 600px;
        object-position: center;
        object-fit: fill;
      }
    }
    &-thumbnails {
      @include mixins.flex-center;
      margin-top: 10px;
      width: 100%;
      img {
        width: 14vw;
        height: 9vw;
        cursor: pointer;
        filter: brightness(100%);

        &.inactive {
          filter: brightness(20%);
        }
      }
    }
    &-space {
      width: 100vw;
      max-height: 70vh;
      position: relative;
      display: flex;
      justify-content: center;
      align-items: center;
    }
  }
  &-navigator {
    position: absolute;
    @include mixins.flex-center;
    height: 45px;
    width: 45px;
    background-color: rgba(0, 0, 0, 0.4);
    font-size: 21px;
    flex-shrink: 0;
    cursor: pointer;
    border-radius: 8px;
    transition: transform 0.3s;
    z-index: 20;

    &:hover {
      transform: scale(1.1);
    }
    &:active {
      transform: scale(0.98);
    }
    i {
      color: var.$white;
    }
    @media #{var.$x-large} {
      height: 54px;
      width: 54px;
    }
    @media #{var.$small} {
      height: 34px;
      width: 34px;
    }
    @media #{var.$small-s} {
      height: 30px;
      width: 30px;
    }
  }
  .prev {
    left: 4%;
    @media #{var.$small-s} {
      left: 2%;
    }
  }
  .next {
    right: 4%;
    @media #{var.$small-s} {
      right: 2%;
    }
  }
  @media #{var.$small} {
    padding: 0;
    &-navigator {
      font-size: 13px;
    }
  }
}
</style>
