<template>
  <div v-if="value" class="section section-howto">
    <img class="section-howto__image" :src="image" alt="" loading="lazy" />
    <div class="section-howto-bg">
      <h2 class="section-howto-title">
        {{ value.title }} <br />
        {{ value.title_2 }}
      </h2>
      <h3 class="section-howto-subtitle">
        {{ value.sub_title }}
      </h3>
      <router-link
        data-gtm="home_page_become_a_vendor_button"
        :to="useGetLocalizedPath('vendor')"
        class="section-howto-button"
      >
        <span>{{ value.button_name }}</span>
      </router-link>
    </div>
  </div>
</template>

<script lang="ts">
import { StoryblokType } from '@/StoryBlok/storyblok.types';
import { defineComponent, computed, SetupContext } from '@vue/composition-api';
import { useGetLocalizedPath } from '@/util/globalHelpers';

export default defineComponent({
  props: {
    value: {
      type: Object as () => StoryblokType,
      default: () => {}
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const image = computed(() => {
      if (!props.value?.Image?.filename) return '';

      const imageService = 'https://img2.storyblok.com/';
      const path = props.value.Image.filename.replace(imageService, '');
      return (
        imageService +
        (root.$mq && root.$mq.desktop ? '1600x350/smart/' : '330x172/smart/') +
        path
      );
    });

    return { image, useGetLocalizedPath };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.section-howto {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  justify-content: flex-start;
  border: none;
  padding: 0;
  position: relative;
  overflow: hidden;

  &,
  & * {
    box-sizing: border-box;
  }

  &__image {
    position: absolute;
    bottom: 0;
    display: block;
    margin-left: auto;
    margin-right: auto;
    width: 100%;
  }

  .section-howto-bg {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;

    width: 100%;
    height: 280px;

    background-size: cover;
    background-position: left center;

    .section-howto-title {
      @include mixins.font-28px-38lh-Black;
      margin: 0 0 12px;
      text-align: center;

      @media #{var.$small} {
        @include mixins.font-18px-24lh-Medium;
        margin: 0 0 8px;
      }
    }

    .section-howto-subtitle {
      @include mixins.font-18px-24lh-Regular;
      margin: 0 0 28px;
      color: var.$home-subtitle;
      text-align: center;
    }

    .section-howto-button {
      @include mixins.font-16px-22lh-Medium;
      position: relative;
      display: flex;
      flex-direction: row;
      align-items: center;
      justify-content: center;
      margin: 0;
      border-radius: 4px;
      min-width: 233px;
      min-height: 48px;

      background: var.$blue-2;
      overflow: hidden;
      outline: none !important;
      cursor: pointer;
      box-shadow: 0 2px 4px rgba(0, 0, 0, 0.08);

      span {
        color: var.$white;
      }
    }

    @media #{var.$small} {
      height: 172px;
      background-size: contain;
      background-repeat: no-repeat;
      background-position: bottom center;
    }
  }

  @media #{var.$small} {
    margin: 0 0 45px;
  }
}
</style>
