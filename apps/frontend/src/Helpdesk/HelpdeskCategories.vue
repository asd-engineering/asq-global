<template>
  <div class="helpdesk-stories">
    <section class="helpdesk-stories__header">
      <BackButton :fallback="useGetLocalizedPath('helpdesk')" />
      <h1>
        {{ $t(`helpdesk.categories.${helpdeskCategorySlug}.stories_header`) }}
      </h1>
    </section>
    <p class="helpdesk-stories__description">
      {{ $t(`helpdesk.categories.${helpdeskCategorySlug}.description`) }}
    </p>
    <HelpdeskSearch />
    <section
      v-if="!loading && Object.values(stories)[0].length > 0"
      class="helpdesk-stories__content"
    >
      <div
        v-for="(entry, index) in Object.entries(stories)"
        id="stories"
        :key="index"
        class="helpdesk-stories__content-category"
      >
        <p v-if="entry[0] !== 'main'">{{ entry[0] }}</p>
        <HelpdeskStoryCard
          v-for="(story, index) in entry[1]"
          :key="index"
          :story="story"
          :category-slug="helpdeskCategorySlug"
        />
      </div>
      <PagePagination
        v-if="page && maxPage > 1"
        v-model="page"
        class="helpdesk-stories__content-pagination"
        :pages="maxPage"
      />
    </section>
    <section
      v-else-if="!loading && Object.values(stories)[0].length === 0"
      class="helpdesk-stories__content"
    >
      <HelpdeskStoryCard :story="null" :category-slug="helpdeskCategorySlug" />
    </section>
    <Spinner v-else-if="loading" />
    <HelpdeskFooter />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  onMounted,
  SetupContext,
  computed,
  reactive,
  watch
} from '@vue/composition-api';
import { SITE_URL } from '@/App.vue';
import { HelpdeskArticleType } from '@/Helpdesk/helpdesk.types';
import { HelpdeskRoutes } from '@/Helpdesk/helpdesk.const';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { useMeta } from '@/shared/composables/useMeta';
import {
  GetAllFaqCategoryStoriesQuery,
  GetAllFaqCategoryStoriesQueryVariables,
  useGetAllFaqCategoryStoriesQuery,
  FaqStory
} from '@/generated-types/graphql.types';
import qs, { ParsedQuery } from 'query-string';
import {
  UseQueryOptions,
  UseQueryReturn
} from '@vue/apollo-composable/dist/useQuery';
import PagePagination from '@/components/PagePagination.vue';
import BackButton from '@/components/BackButton.vue';
import HelpdeskFooter from '@/Helpdesk/components/HelpdeskFooter.vue';
import HelpdeskStoryCard from '@/Helpdesk/components/HelpdeskStoryCard.vue';
import Spinner from '@/uikit/Spinner.vue';
import HelpdeskSearch from '@/Helpdesk/components/HelpdeskSearch.vue';

export default defineComponent({
  components: {
    BackButton,
    HelpdeskFooter,
    HelpdeskSearch,
    HelpdeskStoryCard,
    PagePagination,
    Spinner
  },
  setup(_: unknown, context: SetupContext) {
    const { root } = context;
    const helpdeskCategorySlug = computed(() => {
      const params = root.$route.params;
      return params.helpdeskCategorySlug;
    });
    const stories = ref<Record<string, HelpdeskArticleType[]>>({
      main: []
    });
    const page = ref<number>(1);
    const pageSize = ref<number>(10);
    const maxPage = ref<number>(1);

    const queryVariables = reactive<GetAllFaqCategoryStoriesQueryVariables>({
      slug: helpdeskCategorySlug.value,
      pagination: {
        page: page.value,
        size: pageSize.value
      }
    });
    const queryOptions = reactive<
      UseQueryOptions<
        GetAllFaqCategoryStoriesQuery,
        GetAllFaqCategoryStoriesQueryVariables
      >
    >({
      enabled: !!helpdeskCategorySlug.value
    });
    const {
      onResult,
      refetch,
      loading
    }: UseQueryReturn<
      GetAllFaqCategoryStoriesQuery,
      GetAllFaqCategoryStoriesQueryVariables
    > = useGetAllFaqCategoryStoriesQuery(queryVariables, queryOptions);

    onResult(result => {
      if (!result?.data?.get_all_faq_category_stories) return;

      maxPage.value = Math.ceil(
        result.data.get_all_faq_category_stories.total / 10
      );
      const _stories = result.data.get_all_faq_category_stories.stories;
      const data: HelpdeskArticleType[] = _stories?.map((story: FaqStory) => {
        return {
          title: story.name,
          description: story.description,
          text: story.truncated_content,
          slug_en: story.slug_en,
          slug_nl: story.slug_nl
        };
      });
      // group data stories by the description field value
      stories.value = data.reduce(
        (
          acc: Record<string, HelpdeskArticleType[]>,
          story: HelpdeskArticleType
        ) => {
          const key = story.description || 'main';
          if (!acc[key]) {
            acc[key] = [];
          }
          acc[key].push(story);
          return acc;
        },
        {}
      );

      if (!data.length) {
        page.value = 1;
      }

      history.replaceState(
        {},
        null,
        page.value === 1 ? window.location.pathname : `?page=${page.value}`
      );

      useMeta({
        title: `${root
          .$t(
            `helpdesk.categories.${helpdeskCategorySlug.value}.stories_header`
          )
        } | ASQ Global`,
        description: root
          .$t(`helpdesk.categories.${helpdeskCategorySlug.value}.description`),
        url: `${SITE_URL}${window.location.pathname}`,
        noIndex: false
      });
    });

    watch(
      () => page.value,
      () => {
        if (page.value) {
          queryVariables.pagination.page = page.value;
          refetch(queryVariables);
          root.$scrollTo('#stories', 500, {
            offset: -200
          });
        }
      },
      { immediate: true }
    );

    watch(
      () => globalThis.$i18n.locale,
      () => {
        refetch(queryVariables);
      }
    );

    onMounted(() => {
      const currentQueryParams: ParsedQuery = qs.parse(location.search, {
        arrayFormat: 'bracket'
      });
      page.value =
        currentQueryParams.page && Number(currentQueryParams.page) > 0
          ? Number(currentQueryParams.page)
          : 1;
      queryVariables.pagination.page = page.value;
      refetch(queryVariables);
    });

    return {
      helpdeskCategorySlug,
      loading,
      maxPage,
      stories,
      page,
      HelpdeskRoutes,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.helpdesk-stories {
  @include mixins.flex-column-center;
  max-width: 1280px;
  margin: auto;

  .helpdesk-search {
    width: 40%;

    @media #{var.$small} {
      width: 100%;
    }
  }

  &__header {
    display: grid;
    grid-template-columns: 10% 90%;
    width: 100%;
    position: relative;

    @media #{var.$small} {
      @include mixins.flex-column-center;
      margin-bottom: 40px;
    }

    h1 {
      position: absolute;
      left: 50%;
      transform: translateX(-50%);
      text-align: center;
      width: 80%;

      @media #{var.$small} {
        position: relative;
        left: unset;
        transform: unset;
      }
    }

    .back {
      margin-bottom: 0;
      width: 130px;

      @media #{var.$small} {
        margin-top: unset;
        margin-bottom: 40px;
      }
    }
  }

  &__description {
    margin-bottom: 40px;
  }

  &__content {
    padding-top: 20px;
    @include mixins.flex-column-center;
    gap: 25px;

    &-pagination {
      width: 100%;
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 20px 0 40px;
    }

    &-category {
      padding-top: 20px;
      @include mixins.flex-column-center;
      gap: 25px;
      width: 100%;

      p {
        font-size: 1.5rem;
        font-weight: bold;
        color: var.$dark-7;
      }
    }
  }

  .preloader {
    min-height: unset;
    justify-content: center;
    margin-top: 20px;

    ::v-deep.spinner {
      padding: 25px;
      border: 15px solid var.$dark-7;
      border-top: 15px solid var.$blue-1;
    }
  }
}
</style>
