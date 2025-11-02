<template>
  <div v-if="article" v-editable="article" class="helpdesk-page">
    <section class="header">
      <BackButton
        :fallback="
          useGetLocalizedPath(`${HelpdeskRoutes.Main}/${helpdeskCategorySlug}`)
        "
      />
      <div class="header-category">
        <router-link
          :to="
            useGetLocalizedPath(
              `${HelpdeskRoutes.Main}/${helpdeskCategorySlug}`
            )
          "
        >
          <p class="header-category-link">
            {{
              $t(`helpdesk.categories.${helpdeskCategorySlug}.stories_header`)
            }}
          </p>
        </router-link>
      </div>
    </section>
    <component
      :is="value.component"
      v-for="value in article.content.block"
      :key="value._uid"
      :blok="value"
    ></component>
    <HelpdeskFooter />
    <TrustPublication />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  ref,
  watch,
  reactive,
  SetupContext,
  getCurrentInstance
} from '@vue/composition-api';
import BackButton from '@/components/BackButton.vue';
import TrustPublication from '@/components/TrustPublication.vue';
import HelpdeskFooter from '@/Helpdesk/components/HelpdeskFooter.vue';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { Nullable } from '@/typings/global';
import { HelpdeskRoutes } from '@/Helpdesk/helpdesk.const';
import {
  useGetHelpdeskStoryQuery,
  GetHelpdeskStoryQuery,
  GetHelpdeskStoryQueryVariables
} from '@/generated-types/graphql.types';
import {
  UseQueryOptions,
  UseQueryReturn
} from '@vue/apollo-composable/dist/useQuery';
import { useMeta } from '@/shared/composables/useMeta';
import { SITE_URL } from '@/App.vue';
import { useStoryblokBridge } from '@/shared/composables/useStoryblokBridge';
import { BlogArticleType } from '@/Blog/blog.types';
import { ApolloQueryResult } from 'apollo-client/core/types';

export default defineComponent({
  components: {
    BackButton,
    HelpdeskFooter,
    TrustPublication
  },
  setup(_: unknown, context: SetupContext) {
    const { root } = context;
    const instance = getCurrentInstance();
    const helpdeskCategorySlug = computed(
      () => root.$route.params.helpdeskCategorySlug
    );
    const helpdeskArticleSlug = computed(
      () =>
        `${root.$route.params.helpdeskCategorySlug}/${root.$route.params.helpdeskArticleSlug}`
    );
    const article = ref<Nullable<BlogArticleType>>(null);
    const preview = root.$route.query._storyblok_version === '';

    const queryVariables = reactive<GetHelpdeskStoryQueryVariables>({
      slug: helpdeskArticleSlug.value,
      preview
    });
    const queryOptions = reactive<
      UseQueryOptions<GetHelpdeskStoryQuery, GetHelpdeskStoryQueryVariables>
    >({
      enabled: !!helpdeskArticleSlug.value
    });
    const {
      onResult,
      refetch
    }: UseQueryReturn<GetHelpdeskStoryQuery, GetHelpdeskStoryQueryVariables> =
      useGetHelpdeskStoryQuery(queryVariables, queryOptions);

    onResult((result: ApolloQueryResult<GetHelpdeskStoryQuery>) => {
      if (!result?.data?.get_helpdesk_story) return;

      const data = JSON.parse(result.data.get_helpdesk_story.story);
      article.value = data?.story;
      console.log(article.value.full_slug);
      if (globalThis.$i18n.locale === 'en') {
        history.replaceState(
          {},
          null,
          `${SITE_URL}/${article.value.full_slug}`
        );
      }

      useMeta({
        title: article.value?.content?.metadata?.title,
        description: article.value?.content?.metadata?.description,
        url: `${SITE_URL}/${article.value.full_slug}`,
        noIndex: false
      });
    });

    /**
     * Watch for locale change and refetch the blog article content
     */
    watch(
      () => globalThis.$i18n.locale,
      () => {
        refetch();
      }
    );

    watch(
      () => helpdeskArticleSlug.value,
      (newSlug, oldSlug) => {
        if (newSlug && newSlug !== oldSlug) {
          queryVariables.slug = newSlug;
          refetch();
        }
      },
      { immediate: true }
    );

    if (window.location.search.includes('_storyblok')) {
      // load the bridge only inside of Storyblok Editor
      useStoryblokBridge(article);
      instance.$on('storyPublished', refetch);
    }

    return {
      article,
      helpdeskCategorySlug,
      HelpdeskRoutes,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.helpdesk-page {
  max-width: 1280px;
  margin: 0 auto;
  position: relative;

  .mark {
    ::v-deep p {
      text-align: justify;
    }
  }

  .header {
    width: 100%;
    display: flex;
    justify-content: space-between;
    align-items: center;

    @media (max-width: 540px) {
      flex-direction: column;
    }

    .back {
      width: 130px;
      margin-top: 0;
      margin-bottom: 14px;
    }

    &-category {
      display: flex;
      flex-direction: row;
      gap: 10px;

      &-link {
        font-weight: bold;
        color: var.$blue-2;
      }
    }
  }

  .mark {
    margin-bottom: 0;
  }

  .heroImage {
    margin: 20px auto;
  }

  .footer {
    margin-bottom: 50px;

    &-title {
      padding: 15px;
    }

    &-text {
      padding: 15px;
      font-style: normal;
      font-weight: normal;
      font-size: 18px;
      line-height: 24px;
      color: var.$dark-6;
    }
  }
}
</style>
