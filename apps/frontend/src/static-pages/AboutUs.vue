<template>
  <Loader v-if="loading" :loading="loading" />
  <div v-else>
    <div v-if="story && story.content" class="about-us">
      <component
        :is="value.component"
        v-for="value in story.content.body"
        :key="value._uid"
        :blok="value"
      ></component>
    </div>
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  getCurrentInstance,
  onMounted,
  ref,
  SetupContext,
  watch
} from '@vue/composition-api';
import Loader from '@/components/Loader.vue';
import { useMeta } from '@/shared/composables/useMeta';
import { SITE_URL } from '@/App.vue';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import {
  GetAboutUsPageContentQuery,
  GetAboutUsPageContentQueryVariables,
  useGetAboutUsPageContentQuery
} from '@/generated-types/graphql.types';
import { useStoryblokBridge } from '@/shared/composables/useStoryblokBridge';

export default defineComponent({
  components: {
    Loader
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const instance = getCurrentInstance();

    const {
      result,
      loading,
      refetch
    }: UseQueryReturn<
      GetAboutUsPageContentQuery,
      GetAboutUsPageContentQueryVariables
    > = useGetAboutUsPageContentQuery({ enabled: true });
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
            result.value.get_about_us_cms_content.story
          ).story;
        }
      },
      { immediate: true }
    );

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

    onMounted(() => {
      useMeta({
        title: root.$i18n.t('meta.about_us.title_tag'),
        description: root.$i18n.t('meta.about_us.description_tag'),
        url: `${SITE_URL}/about-us`,
        noIndex: false
      });
    });

    return { story, loading };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.about-us {
  @include mixins.flex-column-center;

  ::v-deep.heroImage {
    margin-bottom: 30px;
    width: 100% !important;
    @media (max-width: 780px) {
      width: unset !important;
    }
  }
  ::v-deep img {
    width: 100% !important;
    @media (max-width: 780px) {
      width: unset !important;
    }
  }
  ::v-deep.storyblok-grid {
    gap: 30px;
  }
  ::v-deep.storyblok-grid:first-child {
    .heroImage {
      width: unset !important;
      img {
        width: unset !important;
      }
    }
  }
}
</style>
