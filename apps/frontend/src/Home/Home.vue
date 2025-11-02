<template>
  <div v-if="story && story.content" class="page home-page">
    <component
      :is="value.component"
      v-for="value in story.content.body"
      :key="value._uid"
      :blok="value"
      @structured-data-ready="injectData"
    />
    <TrustPublication />
    <HomeFooter />
    <h2 class="home-page-seo-title">
      {{ $t('home.seo_text.top_meeting_venues.title') }}
    </h2>
    <p class="home-page-seo-text">
      {{ $t('home.seo_text.top_meeting_venues.text') }}
    </p>
    <h2 class="home-page-seo-title">
      {{ $t('home.seo_text.book_the_ideal_meeting_venue.title') }}
    </h2>
    <p class="home-page-seo-text">
      {{ $t('home.seo_text.book_the_ideal_meeting_venue.text') }}
    </p>
    <PageFAQ :questions="faqQuestions" @structured-data-ready="injectData" />
  </div>
</template>

<script lang="ts">
import HomeFooter from '@/Home/HomeFooter.vue';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import { AuthPopups } from '@/Authentication/authentication.const';
import TrustPublication from '@/components/TrustPublication.vue';
import {
  computed,
  defineComponent,
  onMounted,
  SetupContext,
  onUnmounted,
  watch,
  ref,
  getCurrentInstance
} from '@vue/composition-api';
import { Nullable } from '@/typings/global';
import useStructuredData, {
  UseStructuredDataReturn
} from '@/shared/composables/useStructuredData';
import { SITE_URL } from '@/App.vue';
import PageFAQ from '@/components/PageFAQ.vue';
import { PageFAQQuestion } from '@/components/component.types';
import {
  GetHomePageContentQuery,
  GetHomePageContentQueryVariables,
  useGetHomePageContentQuery
} from '@/generated-types/graphql.types';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { useStoryblokBridge } from '@/shared/composables/useStoryblokBridge';

export default defineComponent({
  components: {
    PageFAQ,
    TrustPublication,
    HomeFooter
  },
  setup(_: any, context: SetupContext) {
    const instance = getCurrentInstance();
    const { root } = context;
    const {
      result,
      refetch
    }: UseQueryReturn<
      GetHomePageContentQuery,
      GetHomePageContentQueryVariables
    > = useGetHomePageContentQuery({ enabled: true });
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
            result.value.get_home_page_cms_content.story
          ).story;
        }
      },
      { immediate: true }
    );

    const {
      injectStructuredData,
      ejectStructuredData
    }: UseStructuredDataReturn = useStructuredData();
    const schemaOrgInfo = computed(() => {
      // https://schema.org
      // https://www.searchenginejournal.com/google-site-names/467892/
      return {
        '@context': 'https://schema.org',
        '@graph': [
          {
            '@type': 'Organization',
            name: 'ASQ Global B.V.',
            url: `${SITE_URL}${root.$router.currentRoute.path}`,
            logo: 'https://media.asq.global/gallery/assets/home/logo_8_new_Y9FP-Fb5m.png',
            contactPoint: {
              '@type': 'ContactPoint',
              telephone: '+31 20 204 4544',
              contactType: 'Customer service'
            },
            sameAs: [
              'https://www.instagram.com/asq.global/',
              'https://www.facebook.com/ASQ Global/',
              'https://linkedin.com/company/asq-global',
              'https://twitter.com/we_meet_NL'
            ]
          },
          {
            '@type': 'WebSite',
            name: 'ASQ Global',
            url: SITE_URL,
            potentialAction: {
              '@type': 'SearchAction',
              target: `${SITE_URL}/search?q={search_term_string}`,
              'query-input': 'required name=search_term_string'
            }
          }
        ]
      };
    });

    const makeAuthRedirect = (): void => {
      const query = root.$route.query;
      const state: string | Nullable<string>[] = query?.state;

      if (state && typeof state === 'string') {
        query.authPopup = AuthPopups[state];
      }
      globalThis.$router.replace({
        name:
          globalThis.$i18n.locale !== 'nl'
            ? `en-${ROUTE_LIST_NAMES.MAIN}`
            : ROUTE_LIST_NAMES.MAIN,
        query: {
          ...query,
          token: null,
          email_token: null,
          ['verify-email']: null,
          ['verify-phone-with-link']: null,
          redirect_url: null
        }
      });
    };

    /**
     * Watch for locale change and refetch the home page content
     */
    watch(
      () => globalThis.$i18n.locale,
      () => {
        refetch();
      }
    );

    /**
     * Update structured data to the page when FAQ is loaded
     * @param structuredData
     */
    const injectData = (structuredData: any): void => {
      const data = schemaOrgInfo.value;
      data['@graph'].push(structuredData);

      injectStructuredData({
        '@context': 'https://schema.org',
        ...data
      });
    };

    const faqQuestions: PageFAQQuestion[] = computed(() => [
      {
        question: root.$t('home.faq.question_1.title'),
        answer: root.$t('home.faq.question_1.answer')
      },
      {
        question: root.$t('home.faq.question_2.title'),
        answer: root.$t('home.faq.question_2.answer')
      },
      {
        question: root.$t('home.faq.question_3.title'),
        answer: root.$t('home.faq.question_3.answer')
      },
      {
        question: root.$t('home.faq.question_4.title'),
        answer: root.$t('home.faq.question_4.answer')
      }
    ]);

    if (window.location.search.includes('_storyblok')) {
      // load the bridge only inside of Storyblok Editor
      useStoryblokBridge(story);
      instance.$on('storyPublished', refetch);
    }

    onMounted(() => {
      injectStructuredData(schemaOrgInfo.value);
      makeAuthRedirect();
    });

    onUnmounted(() => {
      ejectStructuredData();
    });

    return {
      story,
      faqQuestions,
      injectData
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.heroImage {
  margin: 0 auto;
  box-shadow: var.$shadow-blue-2;
  border-radius: 10px;

  img {
    border-radius: 10px;
  }
}

.home-page {
  @include mixins.flex-column-stretch-start;
  min-height: calc(100vh - 62px);

  &,
  & * {
    box-sizing: border-box;
  }

  .hero-image {
    width: 100%;
    display: flex;
    justify-content: center;
    margin-bottom: 30px;
  }
  &-seo-title {
    margin: 28px 0 20px;

    @media #{var.$small} {
      text-align: center;
    }
  }
  &-seo-text {
    @include mixins.font-16px-22lh-Regular;

    @media #{var.$small} {
      text-align: center;
    }
  }
}
</style>
