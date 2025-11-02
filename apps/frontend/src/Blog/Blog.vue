<template>
  <div v-if="stories.length">
    <h1>WE POST</h1>
    <main class="blog">
      <div
        v-for="(blok, key) in stories"
        id="stories"
        :key="key"
        v-editable="blok"
        class="util__flex-eq article"
      >
        <router-link
          :to="{
            path: blok.link
          }"
        >
          <div>
            <img
              :src="
                key > 5
                  ? getImageLink(blok.image.src, true)
                  : getImageLink(blok.image.src, false)
              "
              :data-src="getImageLink(blok.image.src)"
              class="article__img"
              :alt="blok.title"
              :title="blok.title"
              :loading="key > 5 ? 'lazy' : 'eager'"
              :height="$mq.desktop ? 350 : 220"
              v-observe-visibility="{
                callback: visibilityChanged
              }"
              :width="$mq.desktop ? 520 : 320"
            />
            <div class="article__date">{{ blok.date }}</div>
            <div class="article__title">{{ blok.title }}</div>
          </div>
        </router-link>
      </div>
      <PagePagination
        v-if="page && maxPage > 1"
        v-model="page"
        class="blog-pagination-buttons"
        :pages="maxPage"
      />
    </main>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  onMounted,
  SetupContext,
  watch,
  reactive
} from '@vue/composition-api';
import { dateFormat } from '@/util/dates';
import { SITE_URL } from '@/App.vue';
import { visibilityChanged } from '@/util/globalHelpers';
import { StoryType } from '@/Blog/blog.types';
import { BlogRoutes } from '@/Blog/blog.const';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { useMeta } from '@/shared/composables/useMeta';
import qs, { ParsedQuery } from 'query-string';
import PagePagination from '@/components/PagePagination.vue';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import {
  GetAllBlogArticlesQuery,
  GetAllBlogArticlesQueryVariables,
  useGetAllBlogArticlesQuery
} from '@/generated-types/graphql.types';
import EventBus from '@/shared/services/eventBus';

export default defineComponent({
  components: { PagePagination },
  setup(_: unknown, context: SetupContext) {
    const { root } = context;
    const stories = ref<StoryType[]>([]);
    const page = ref<number>(1);
    const pageSize = ref<number>(10);
    const maxPage = ref<number>(1);
    const getAllBlogArticlesQueryVariables =
      reactive<GetAllBlogArticlesQueryVariables>({
        pagination: {
          page: page.value,
          size: pageSize.value
        }
      });

    const {
      onResult,
      refetch
    }: UseQueryReturn<
      GetAllBlogArticlesQuery,
      GetAllBlogArticlesQueryVariables
    > = useGetAllBlogArticlesQuery(getAllBlogArticlesQueryVariables);

    onResult(result => {
      maxPage.value = Math.ceil(
        result.data.get_all_blog_articles.total / pageSize.value
      );
      const _stories = result.data.get_all_blog_articles.stories;

      stories.value = _stories.map((story: Record<string, string>) => {
        const data = JSON.parse(story.story);
        const title = data.name;
        return {
          link:
            globalThis.$i18n.locale === 'nl'
              ? data.full_slug
              : data.translated_slugs[0].path || data.full_slug,
          title:
            globalThis.$i18n.locale === 'nl'
              ? title
              : data.translated_slugs[0].name || title,
          image: {
            alt: data.content.thumbnail.alt,
            src: data.content.thumbnail.filename
          },
          date: dateFormat(data.created_at, 'DD MMM YY')
        };
      });
      if (!_stories.length) {
        page.value = 1; // see page.value watcher, it will refetch the data
      }

      history.replaceState(
        {},
        null,
        page.value === 1 ? window.location.pathname : `?page=${page.value}`
      );

      useMeta({
        title: root.$i18n.t('meta.blog.title_tag'),
        description: root.$i18n.t('meta.blog.description_tag'),
        url: `${SITE_URL}/${BlogRoutes.BLOG}`,
        noIndex: false
      });
    });

    EventBus.$on('languageSelected', refetch);

    const getImageLink = (src: string, placeholder: boolean): string => {
      // https://www.storyblok.com/docs/Guides/how-to-resize-images
      return `${src}/m/${root.$mq.phone ? 320 : 520}x0${
        placeholder ? '/filters:blur(150):quality(70)' : ''
      }`;
    };

    watch(
      () => page.value,
      () => {
        if (page.value) {
          getAllBlogArticlesQueryVariables.pagination.page = page.value;
          refetch(getAllBlogArticlesQueryVariables);
          root.$scrollTo('#stories', 500, {
            offset: -200
          });
        }
      },
      { immediate: true }
    );

    onMounted(() => {
      const currentQueryParams: ParsedQuery = qs.parse(location.search, {
        arrayFormat: 'bracket'
      });
      page.value =
        currentQueryParams.page && Number(currentQueryParams.page) > 0
          ? Number(currentQueryParams.page)
          : 1;
    });

    return {
      maxPage,
      stories,
      page,
      getImageLink,
      visibilityChanged,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

:root {
  --lh: 1rem;
}
.article {
  padding: 15px;
  margin: 0 auto 30px;
  position: relative;
  flex: 45%;
  max-width: 45%;
  cursor: pointer;
  line-height: var(--lh);

  @media #{var.$small} {
    flex: 100%;
    max-width: 100%;
  }

  &:hover {
    .article__date {
      top: 20px;
    }

    .article__img {
      transform: scale(1.06);
    }

    .article__title {
      bottom: 40px;
    }
  }

  &__date {
    position: absolute;
    top: -10px;
    left: 25px;
    padding: 20px 10px;
    border: 3px solid var.$dark-4;
    background: var.$blue-2;
    color: var.$white;
    font-size: 18px;
    font-weight: 500;
    transition: 0.4s ease-in-out;
  }

  &__img {
    width: 100%;
    object-fit: cover;
    transition: 0.4s ease-in-out;
  }

  &__title {
    @include mixins.font-28px-38lh-Black;
    position: absolute;
    bottom: 0;
    left: 30px;
    color: var.$white;
    max-width: calc(100% - 60px);
    transition: 0.4s ease-in-out;
    text-align: center;
    margin-bottom: 50px;
    width: 100%;
    text-shadow: 1px 1px 2px var.$red-2, 0 0 1em var.$blue-2, 0 0 0.2em var.$blue-2;
  }

  &__description {
    visibility: hidden;
    display: -webkit-box;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
    position: absolute;
    bottom: 30px;
    padding: 15px 30px 0 15px;
    color: var.$white;
    transition: 0.4s ease-in-out;
    opacity: 0;
  }
}

.blog {
  max-width: 1150px;
  margin: 0 auto;
  display: flex;
  flex-wrap: wrap;

  &-pagination-buttons {
    width: 100%;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 20px 0 40px;
  }
}
h1 {
  text-align: center;
  margin-bottom: 50px;
}
.no-more {
  display: flex;
  justify-content: center;
  flex-direction: column;
  border-top: var.$border-1-white;
  padding: 30px 0 15px;

  span {
    line-height: 35px;
    margin: 0 15px;
  }
  .actions {
    display: flex;
    justify-content: center;

    button {
      margin: 0 45px 0 0;
    }
  }
}
</style>
