<template>
  <div v-if="article" v-editable="article" class="page">
    <div class="header">
      <BackButton :fallback="useGetLocalizedPath('how-to')" />
      <div class="header-content">
        <div
          v-if="article.content.author || publicationDate"
          class="publication-info"
        >
          <div v-if="article.content.author" class="publication-info--author">
            <span>{{ $t('common.author') }}: </span>{{ article.content.author }}
          </div>
          <div v-if="publicationDate" class="publication-info--date">
            <span>{{ $t('common.published') }}: </span>{{ publicationDate }}
          </div>
        </div>
        <div class="social-share-area">
          <div class="social-share-area--text">
            {{ $t('social.share_blog') }}
          </div>
          <SocialShare :data="{ ...article.content.metadata, link }" />
        </div>
      </div>
    </div>

    <component
      :is="value.component"
      v-for="value in article.content.block"
      :key="value._uid"
      :blok="value"
    ></component>
    <div class="social-share-bottom__wrapper">
      <SocialShare
        :data="{ ...article.content.metadata, link }"
        :is-on-bottom="true"
      />
    </div>
    <TrustPublication />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  ref,
  watch,
  onUnmounted,
  SetupContext,
  getCurrentInstance
} from '@vue/composition-api';
import BackButton from '@/components/BackButton.vue';
import { dateFormat } from '@/util/dates';
import SocialShare from '@/components/SocialShare.vue';
import { ArticleStructuredDataType } from '@/util/structuredData';
import TrustPublication from '@/components/TrustPublication.vue';
import { HowToArticleType } from '@/HowTo/howto.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import useStructuredData, {
  UseStructuredDataReturn
} from '@/shared/composables/useStructuredData';
import { SITE_URL } from '@/App.vue';
import { Nullable } from '@/typings/global';
import { useMeta } from '@/shared/composables/useMeta';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import {
  GetHowToArticleQuery,
  GetHowToArticleQueryVariables,
  useGetHowToArticleQuery
} from '@/generated-types/graphql.types';
import { useStoryblokBridge } from '@/shared/composables/useStoryblokBridge';
import { ApolloQueryResult } from 'apollo-client/core/types';

export default defineComponent({
  components: {
    TrustPublication,
    BackButton,
    SocialShare
  },
  setup(_: unknown, context: SetupContext) {
    const { root } = context;
    const instance = getCurrentInstance();
    const slug = computed<string>(() => root.$route.params.slug || '');
    const article = ref<Nullable<HowToArticleType>>(null);
    const structuredData = ref<Nullable<ArticleStructuredDataType>>(null);
    const link = ref<string>('');
    const preview = root.$route.query._storyblok_version === '';
    const publicationDate = ref<string>('');
    const {
      injectStructuredData,
      ejectStructuredData
    }: UseStructuredDataReturn = useStructuredData();

    const {
      onResult,
      refetch
    }: UseQueryReturn<GetHowToArticleQuery, GetHowToArticleQueryVariables> =
      useGetHowToArticleQuery(
        { articleSlug: slug.value, preview },
        { enabled: true }
      );

    onResult((result: ApolloQueryResult<GetHowToArticleQuery>) => {
      if (!result?.data?.get_how_to_article) {
        return;
      }

      const data = JSON.parse(result.data.get_how_to_article.story);
      article.value = data?.story;
      publicationDate.value = dateFormat(
        article.value.first_published_at || article.value.created_at,
        'DD MMM YYYY'
      );
      link.value = `${SITE_URL}/${article.value.full_slug}`;
      if (globalThis.$i18n.locale === 'en') {
        history.replaceState({}, null, link.value);
      }

      structuredData.value = {
        '@context': 'https://schema.org',
        '@type': 'HowTo',
        name: article.value?.name,
        image: [article.value?.content?.thumbnail?.filename],
        datePublished: article.value?.first_published_at,
        dateModified: article.value?.published_at,
        author: [
          {
            '@type': 'Person',
            name: article.value?.content?.author
          }
        ]
      };

      useMeta({
        title: article.value?.content?.metadata?.title || '',
        description: article.value?.content?.metadata?.description || '',
        url: link.value,
        imageUrl: article.value?.content?.thumbnail?.filename || '',
        noIndex: false
      });
      injectStructuredData(structuredData.value);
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

    if (window.location.search.includes('_storyblok')) {
      // load the bridge only inside of Storyblok Editor
      useStoryblokBridge(article);
      instance.$on('storyPublished', refetch);
    }

    onUnmounted(() => {
      ejectStructuredData();
    });

    return {
      article,
      link,
      publicationDate,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.page {
  max-width: 1280px;
  margin: 0 auto;
  position: relative;
  .header {
    width: 100%;
    display: flex;
    justify-content: space-between;

    @media (max-width: 540px) {
      flex-direction: column;
    }

    .back {
      width: max-content;
      margin-top: 0;
      margin-bottom: 14px;
    }

    &-content {
      .publication-info {
        padding-left: 5px;
        margin-bottom: 8px;
        color: var.$home-subtitle;
        font-size: 16px;
        font-weight: bold;

        span {
          font-weight: 400;
          font-size: 13px;
          margin-right: 5px;
        }
      }
      .social-share-area {
        text-align: right;
        &--text {
          padding-right: 5px;
          margin-bottom: 2px;
          font-weight: bold;
          color: var.$blue-1;
        }
        .social-share::v-deep {
          margin-top: 0;
          padding-right: 0;
          div {
            padding-top: 0;
          }
        }
      }
    }
  }

  .social-share-bottom {
    &__wrapper {
      display: flex;
      flex-direction: column;
      align-items: center;
      margin-bottom: 30px;
      margin-top: 30px;
    }
  }
}
</style>
