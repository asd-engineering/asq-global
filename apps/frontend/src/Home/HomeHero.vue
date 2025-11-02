<template>
  <div id="hero_search" class="section section-hero">
    <div v-if="blok" class="section-hero__wrapper">
      <img
        ref="img"
        v-if="imgSrc"
        class="section-hero__image"
        :src="imgSrc"
        fetchpriority="high"
        alt="Home page image"
        :title="blok.hero_image ? blok.hero_image.title : 'Home page'"
        :width="imageWidth"
        :height="imageHeight"
      />
    </div>
    <div class="section-hero__content">
      <p class="section-hero__content-subtitle">
        {{ blok.sub_title }}
        <br />
        {{ blok.sub_title_2 }}
      </p>
      <h1 class="section-hero__content-title">
        {{ blok.title }}
      </h1>
      <SearchBar v-if="!$mq.phone" />
    </div>
    <SearchBar v-if="$mq.phone" />
    <h2 class="section-hero-flexible-meeting-title">
      {{ $t('home.flexible_meeting.title') }}
    </h2>
    <p class="section-hero-flexible-meeting-text">
      {{ $t('home.flexible_meeting.text') }}
    </p>
    <WhatWeDoBlock :blok="blok" />
    <HighlightedLocations />
    <Testimonials />
    <HomeInfo
      v-for="info in homeInfoBlocks"
      :key="info.title"
      :title="$t(`home.blocks.${info.name}.title`)"
      :description="$t(`home.blocks.${info.name}.description`)"
      :icon="info.icon"
      :img="info.img"
      :alt="info.alt"
    />
    <div class="section-hero-social_share-block">
      <WMButton
        class="section-hero-social_share-button"
        :aria-label="$t('common.share')"
        icon-only
        color="accent"
        icon-class-name="fa-solid fa-share fa-xl"
      />
      <div class="section-hero-social_share-popup">
        <div v-for="(item, key) in socialSharingOptions" :key="key">
          <ShareNetwork
            v-if="item.social"
            :network="item.name"
            :url="url"
            :title="'ASQ Global'"
            :description="'ASQ Global'"
            :quote="'asqglobal'"
            hashtags="asqglobal"
          >
            <WMButton
              :class="['track', 'socialshare', item.name]"
              :icon-class-name="item.iconName"
              straight
              color="accent"
            >
              <span style="margin-left: 5px">{{
                $t(`common.social_sharing.${item.name}`)
              }}</span>
            </WMButton>
          </ShareNetwork>
          <div v-else>
            <WMButton
              :icon-class-name="item.iconName"
              straight
              color="accent"
              @click="copyLink"
            >
              <span style="margin-left: 5px">{{
                $t(`common.social_sharing.${item.name}`)
              }}</span>
            </WMButton>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import SearchBar from '@/Search/components/SearchBar.vue';
import {
  computed,
  defineComponent,
  onMounted,
  onUnmounted,
  ref,
  SetupContext
} from '@vue/composition-api';
import HighlightedLocations from '@/Home/HighlightedLocations.vue';
import Testimonials from '@/Home/Testimonials.vue';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { StoryblokType } from '@/StoryBlok/storyblok.types';
import WhatWeDoBlock from '@/Home/WhatWeDoBlock.vue';
import useImageResize, {
  UseImageResizeReturn
} from '@/shared/composables/useImageResize';
import { GeoPagesRoutes } from '@/GeoPages/geopages.const';
import { Nullable } from '@/typings/global';
import HomeInfo from '@/Home/HomeInfo.vue';
import { SITE_URL } from '@/App.vue';
import { socialSharingOptions, homeInfoBlocks } from '@/Home/home.const';
import { applyCMSImageFilters } from '@/StoryBlok/helpers';
import { useToast } from 'vue-toastification/composition';

export default defineComponent({
  components: {
    HomeInfo,
    HighlightedLocations,
    SearchBar,
    Testimonials,
    WhatWeDoBlock
  },
  props: {
    blok: {
      type: Object as () => StoryblokType,
      default: () => {}
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const url = ref<String>(`${SITE_URL}${root.$router.currentRoute.path}`);
    const img = ref<Nullable<HTMLImageElement>>(null);
    const { imageWidth, onScreenResize }: UseImageResizeReturn = useImageResize(
      img,
      {
        defaultWidth: 1280,
        beginResizingAt: 1320,
        widthModificator: 40
      }
    );

    const imgSrc = computed<string>(() => {
      if (!props.blok.hero_image || !props.blok.hero_image.filename) {
        return '';
      }

      // https://www.storyblok.com/docs/Guides/how-to-resize-images
      return applyCMSImageFilters(
        props.blok.hero_image.filename,
        imageWidth.value
      );
    });

    const imageHeight = computed<number>(() => {
      const aspectRatio = 16 / 9;
      return Math.round(imageWidth.value / aspectRatio);
    });

    const toast = useToast();
    const copyLink = () => {
      root.$copyText(SITE_URL);
      toast.success(root.$i18n.t('common.social_sharing.link_copied'));
    };

    const goToLocations = (): void =>
      globalThis.$router.push(useGetLocalizedPath(GeoPagesRoutes.CITIES));

    onMounted(() => {
      window.addEventListener('resize', onScreenResize);
      onScreenResize();
    });

    onUnmounted(() => {
      window.removeEventListener('resize', onScreenResize);
    });

    return {
      homeInfoBlocks,
      imageHeight,
      imageWidth,
      img,
      imgSrc,
      socialSharingOptions,
      url,
      copyLink,
      goToLocations
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.section-hero {
  @include mixins.flex-column-stretch-start;
  margin: 40px 0 0;
  border: none;
  padding: 0;
  position: relative;

  &,
  & * {
    box-sizing: border-box;
  }

  &__wrapper {
    width: 100%;
    max-height: 650px;
    overflow: hidden;
    height: 549px;
    display: flex;
    align-items: center;
    box-shadow: var.$shadow-blue-2;

    @media #{var.$small} {
      justify-content: center;
      height: auto;
      max-height: 350px;
    }
  }

  &__image {
    display: block;
    width: 100%;

    @media screen and (max-width: 720px) {
      height: 100%;
      min-height: 100%;
      object-fit: cover;
      object-position: center;
    }
  }
  &-flexible-meeting-title {
    margin: 40px 0 28px;
    text-align: center;
    @include mixins.font-28px-38lh-Black;
  }
  &-flexible-meeting-text {
    margin-bottom: 60px;
    text-align: center;
    @include mixins.font-16px-22lh-Regular;
  }

  &-social_share-button {
    height: 52px;
    width: 52px;
    border-bottom-left-radius: 0;
    border-top-left-radius: 0;
    border-left: none;
    z-index: 1000;
    transition: all 0.2s linear;
  }
  &-social_share-popup {
    visibility: hidden;
    padding-top: 52px;
    position: fixed;
    left: 0;
    top: 30%;
    opacity: 0;
    z-index: 999;
    width: 220px;
    background-color: var.$gray-bg;
    transform: translateX(-168px);
    border-radius: 5px;
    transition: all 0.2s linear;

    .ui-button {
      border-radius: unset;
      border-bottom: none;
    }
    .email {
      border-bottom-right-radius: 5px;
      border-bottom: var.$border-1-dark-4;
    }
  }
  &-social_share-block {
    position: fixed;
    left: 0;
    top: 30%;
    height: auto;
    width: auto;
    z-index: 1000;
    &:hover {
      .section-hero-social_share-popup {
        visibility: visible;
        opacity: 1;
        transform: translateX(0);
        transition-delay: 0s;
      }
      .section-hero-social_share-button {
        transform: translateX(168px);
        border: none;
        box-shadow: none;
        background-color: var.$gray-bg;
        transition-delay: 0s;
      }
    }
  }
  &__content {
    @include mixins.flex-column-start;
    margin: 0;
    border: none;
    padding: 60px;
    width: calc(100% - 80px);
    height: 549px;
    background-size: cover !important;
    z-index: 1;
    position: absolute;

    &-subtitle {
      @include mixins.font-improve-readability-small;
      font-weight: 800;
      @include mixins.font-20px-26lh-Regular;
      margin: 0 0 10px;
      color: var.$white;

      @media #{var.$small} {
        @include mixins.font-18px-24lh-Regular;
        width: 100%;
        text-align: center;
      }
      @media #{var.$small-s} {
        font-size: 16px;
        line-height: 20px;
      }
    }

    &-title {
      @include mixins.font-improve-readability-big;
      @include mixins.font-86px-90px-Fat;
      margin: 0 0 80px;
      color: var.$white;
      font-size: 70px;

      @media #{var.$large} {
        margin: 0 0 78px;
        font-size: 56px;
        line-height: 60px;
      }

      @media #{var.$medium} {
        margin: 0 0 78px;
        font-size: 56px;
        line-height: 60px;
      }

      @media #{var.$small} {
        margin: 0;
        width: 100%;
        font-size: 36px;
        line-height: 40px;
        text-align: center;
      }

      @media #{var.$small-s} {
        font-size: 28px;
        line-height: 32px;
      }
    }

    @media #{var.$large} {
      height: 425px;
    }

    @media #{var.$medium} {
      padding: 60px 28px;
      height: 456px;
    }

    @media #{var.$small} {
      height: auto;
      width: 100%;
      padding: 35px;
    }
    @media #{var.$small-s} {
      padding: 20px 35px;
    }
  }

  @media #{var.$large} {
    margin: 40px 0 0;
  }

  @media #{var.$medium} {
    margin: 40px 0 0;
    padding: 0 16px;
  }

  @media #{var.$small} {
    margin: 0 0 33px;
    padding: 0;
  }
}
</style>
