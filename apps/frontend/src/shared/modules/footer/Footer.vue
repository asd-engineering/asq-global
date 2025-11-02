<template>
  <div class="main-footer">
    <div class="main-footer-container">
      <section v-if="footer">
        <component
          :is="value.component"
          v-for="value in footer.body"
          :key="value._uid"
          :blok="value"
        ></component>
      </section>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed, watch, getCurrentInstance, ref } from '@vue/composition-api';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import {
  GetFooterContentQuery,
  GetFooterContentQueryVariables,
  useGetFooterContentQuery
} from '@/generated-types/graphql.types';
import { useStoryblokBridge } from '@/shared/composables/useStoryblokBridge';

export default defineComponent({
  setup() {
    const instance = getCurrentInstance();

    const {
      result,
      refetch
    }: UseQueryReturn<GetFooterContentQuery, GetFooterContentQueryVariables> =
      useGetFooterContentQuery({ enabled: true });
    const storyBase = ref<any>(null);
    const story = computed({
      get: () => storyBase.value,
      set: (value: any) => (storyBase.value = value)
    });

    watch(
      () => result.value,
      () => {
        if (result.value) {
          storyBase.value = JSON.parse(
            result.value.get_footer_cms_content.story
          ).story;
        }
      },
      { immediate: true }
    );

    const footer = computed(() => {
      return story.value?.content.body.find(
        (item: any) => item.component === 'footer'
      );
    });

    /**
     * Watch for locale change and refetch the home page content
     */
    watch(
      () => globalThis.$i18n.locale,
      () => {
        refetch();
      }
    );

    if (window.location.search.includes('_storyblok')) {
      // load the bridge only inside of Storyblok Editor
      useStoryblokBridge(story);
      instance.$on('storyPublished', refetch);
    }

    return { footer };
  },
  mounted() {
    window.addEventListener('load', () => {
      // run after everything is in-place in the DOM
      // Programmatically Add target="_blank" and ref="noreferrer" to the navigiation block items with
      // `main-footer-privacy` class as those items are rendered by the Storyblok and there is no observable way
      // to add custom properties to the HTML elements in the Storyblok dashboard
      (this as any).$el
        .querySelectorAll('div.main-footer-privacy a')
        .forEach(function (el) {
          el.target = '_blank';
          el.rel = 'noreferrer';
          el.rel = 'noopener';
        });

      (this as any).$el
        .querySelectorAll('.social-media > .storyblok-nav-item > a')
        .forEach(function (el) {
          el.target = '_blank';
          el.rel = 'noreferrer';
          el.rel = 'noopener';
        });
    });
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.main-footer * {
  font-size: 14px !important;
}

.main-footer .storyblok-nav-item a {
  color: var.$dark-3;
}
.main-footer div.mark p {
  padding: 0 !important;
  color: var.$dark-3 !important;
}
.main-footer .storyblok-logo img {
  margin-bottom: 15px;
}
.main-footer p.storyblok-navigation-title {
  color: var.$white;
  min-height: 16px;
}
.main-footer {
  margin-top: auto;
  background-color: var.$dark-1;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 57px 44px 0 44px;

  @media #{var.$small} {
    height: inherit;
  }
  &-socials {
    height: 100%;
    display: flex;

    @media #{var.$small} {
      flex-direction: column;
    }
    .main-footer-social-column {
      width: 204px;
      height: 115px;
      display: flex;
      flex-direction: column;
      a {
        width: fit-content;
        img {
          width: 92px;
        }
      }
      &-title {
        display: block;
        color: var.$white;
        font-size: 12px;
        line-height: 13px;
        letter-spacing: 0.03em;
        margin-bottom: 20px;
      }
      &-item {
        @include mixins.font-16px-22lh-Regular;
        color: var.$home-subtitle;
        letter-spacing: -0.01em;
        margin-bottom: 6px;
      }
      &-subscribe {
        padding: 10px 15px;
        color: var.$white;
        border: var.$border-1-white;
        border-radius: 2px;
      }
    }
  }

  .main-footer-privacy {
    border-top: 1px solid #52575a66;
    width: 100%;
    height: auto;
    display: flex;
    flex-direction: row !important;

    .storyblok-nav-item {
      font-size: 12px;
      line-height: 13px;
      color: var.$home-subtitle;
      margin-right: 20px;
    }
  }
  .story {
    color: var.$white;
  }
  .mark {
    @media #{var.$small} {
      text-align: center;
    }
  }
}
</style>
