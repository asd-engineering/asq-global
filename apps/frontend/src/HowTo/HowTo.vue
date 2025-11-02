<template>
  <div v-if="stories.length" class="how-to">
    <div class="how-to-title">
      <BackButton :fallback="useGetLocalizedPath('')" />
      <h1>{{ $t('how_to.title') }}</h1>
    </div>
    <main class="how-to-list">
      <div
        v-for="(blok, key) in stories"
        id="stories"
        :key="key"
        v-editable="blok"
        class="util__flex-eq story"
      >
        <router-link :to="blok.link">
          <div>
            <img
              :src="
                key > 5
                  ? getImageLink(blok.image.src, true)
                  : getImageLink(blok.image.src, false)
              "
              :data-src="getImageLink(blok.image.src)"
              class="story__img"
              :alt="blok.title"
              :title="blok.title"
              :loading="key > 5 ? 'lazy' : 'eager'"
              :height="$mq.desktop ? 350 : 220"
              v-observe-visibility="{
                callback: visibilityChanged
              }"
              :width="$mq.desktop ? 520 : 320"
            />
            <div class="story__date">{{ blok.date }}</div>
            <div class="story__title">{{ blok.title }}</div>
          </div>
        </router-link>
      </div>
      <PagePagination
        v-if="page && maxPage > 1"
        v-model="page"
        class="how-to-list-pagination-buttons"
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
import {
  useGetAllHowToArticlesQuery,
  GetAllHowToArticlesQuery,
  GetAllHowToArticlesQueryVariables
} from '@/generated-types/graphql.types';
import { dateFormat } from '@/util/dates';
import { SITE_URL } from '@/App.vue';
import { HowToStoryType } from '@/HowTo/howto.types';
import { visibilityChanged } from '@/util/globalHelpers';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { useMeta } from '@/shared/composables/useMeta';
import { HowToRoutes } from '@/HowTo/howto.const';
import qs, { ParsedQuery } from 'query-string';
import PagePagination from '@/components/PagePagination.vue';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import EventBus from '@/shared/services/eventBus';
import BackButton from '@/components/BackButton.vue';

export default defineComponent({
  components: { BackButton, PagePagination },
  setup(_: unknown, context: SetupContext) {
    const { root } = context;
    const stories = ref<HowToStoryType[]>([]);
    const page = ref<number>(1);
    const pageSize = ref<number>(10);
    const maxPage = ref<number>(1);
    const getAllHowToArticlesQueryVariables =
      reactive<GetAllHowToArticlesQueryVariables>({
        pagination: {
          page: page.value,
          size: pageSize.value
        }
      });

    const {
      onResult,
      refetch
    }: UseQueryReturn<
      GetAllHowToArticlesQuery,
      GetAllHowToArticlesQueryVariables
    > = useGetAllHowToArticlesQuery(getAllHowToArticlesQueryVariables);

    onResult(result => {
      if (!result?.data?.get_all_how_to_articles) return;

      maxPage.value = Math.ceil(
        result.data.get_all_how_to_articles.total / pageSize.value
      );
      const _stories = result.data.get_all_how_to_articles.stories;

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
        title: root.$i18n.t('meta.how_to.title_tag'),
        description: root.$i18n.t('meta.how_to.description_tag'),
        url: `${SITE_URL}/${HowToRoutes.HowTo}`,
        noIndex: false
      });
    });

    EventBus.$on('languageSelected', selectedLocale => {
      if (!selectedLocale) return;

      refetch(getAllHowToArticlesQueryVariables);
    });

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
          getAllHowToArticlesQueryVariables.pagination.page = page.value;
          refetch(getAllHowToArticlesQueryVariables);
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
.how-to {
  &-title {
    margin-bottom: 50px;
    .back {
      position: absolute;
      left: 12px;
      width: 130px;
      @media #{var.$small} {
        position: unset;
        margin: 0 auto 40px;
      }
    }
    h1 {
      text-align: center;
      padding: 3px 0;
    }
  }
}
.story {
  padding: 20px;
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
    .story__date {
      //top: 20px;
      //right: 50%;
      //transform: translateX(-50%);
    }

    .story__img {
      //transform: scale(1.02);
    }

    .story__title {
      transform: translate(-50%, -50%) scale(1.06);
    }
  }

  &__date {
    position: absolute;
    top: 0;
    right: 0;
    padding: 16px 10px;
    width: 70%;
    border-radius: 2px;
    text-align: center;
    background: rgba(var.$blue-1, 0.99);
    color: var.$dark-5;
    font-size: 18px;
    font-weight: 500;
    transition: all 0.4s ease-in-out;
  }

  &__img {
    width: 100%;
    object-fit: cover;
    border-radius: 5px;
    transition: 0.4s ease-in-out;
  }

  &__title {
    @include mixins.font-28px-38lh-Black;
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    text-align: center;
    margin: auto;
    color: var.$white;
    max-width: calc(100% - 60px);
    transition: 0.4s ease-in-out;
    width: 100%;
    -webkit-text-stroke: 1px var.$dark-1;
  }
}
.how-to-list {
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
