<template>
  <div class="entities-list">
    <RegionsBlock />
    <CitiesBlock id="cities-block" />
    <div
      v-for="(seo, index) in $t('geo_pages.seo_text', { returnObjects: true })"
      :key="index"
      class="entities-list__seo-text"
    >
      <h2 class="entities-list__seo-text__title">{{ seo.title }}</h2>
      <!-- eslint-disable vue/no-v-html -->
      <p class="entities-list__seo-text__description" v-html="seo.description" />
      <!-- eslint-enable -->
    </div>
    <PageFAQ
      v-if="faqQuestions && faqQuestions.length > 0"
      :questions="faqQuestions"
      @structured-data-ready="injectData"
    />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  SetupContext,
  onMounted,
  onUnmounted,
  computed
} from '@vue/composition-api';
import RegionsBlock from '@/GeoPages/components/RegionsBlock.vue';
import CitiesBlock from '@/GeoPages/components/CitiesBlock.vue';
import { useMeta } from '@/shared/composables/useMeta';
import { SITE_URL } from '@/App.vue';
import { GeoPagesRoutes } from '@/GeoPages/geopages.const';
import EventBus from '@/shared/services/eventBus';
import useStructuredData, {
  UseStructuredDataReturn
} from '@/shared/composables/useStructuredData';
import PageFAQ from '@/components/PageFAQ.vue';
import { PageFAQQuestion } from '@/components/component.types';

export default defineComponent({
  components: {
    PageFAQ,
    RegionsBlock,
    CitiesBlock
  },
  setup(_: unknown, context: SetupContext) {
    const { root } = context;

    const faqQuestions = computed<PageFAQQuestion[]>(
      () =>
        root.$t('geo_pages.locations_page.faq', {
          returnObjects: true
        }) as PageFAQQuestion[]
    );

    const {
      injectStructuredData,
      ejectStructuredData
    }: UseStructuredDataReturn = useStructuredData();

    const injectData = (structuredData: Record<string, any>): void => {
      const data = {
        '@context': 'https://schema.org',
        '@graph': []
      };
      data['@graph'].push(structuredData);
      injectStructuredData({
        ...data
      });
    };

    EventBus.$on('onBreadcrumbsReady', (data: Record<string, any>) => {
      injectData(data);
    });

    onMounted(() => {
      useMeta({
        title: root.$i18n.t('meta.locations.title_tag'),
        description: root.$i18n.t('meta.locations.description_tag'),
        url: `${SITE_URL}/${GeoPagesRoutes.CITIES}`,
        noIndex: false
      });
    });

    onUnmounted(() => {
      ejectStructuredData();
    });

    return { faqQuestions, injectData };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.entities-list {
  max-width: 1280px;
  margin: 0 auto;

  &__seo-text {
    margin: 30px 0;

    &__title {
      text-align: center;
      margin-bottom: 10px;
    }

    &__description {
      text-align: justify;
    }
  }
}
</style>
