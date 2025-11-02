<template>
  <div class="error-container">
    <div class="bg-container">
      <img
        src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-368,h-267"
        class="bg"
        alt="City background"
      />
    </div>
    <h1>{{ $t('status_pages.not_found.label_header') }}</h1>
    <p class="info">
      {{ $t('status_pages.not_found.label_info') }}
    </p>
    <router-link class="button" :to="{ name: ROUTE_LIST_NAMES.MAIN }">
      {{ $t('status_pages.not_found.button_label_primary') }}
    </router-link>
  </div>
</template>

<script lang="ts">
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import {
  defineComponent,
  onMounted,
  SetupContext,
  onUnmounted
} from '@vue/composition-api';
import { useMeta } from '@/shared/composables/useMeta';
import { SITE_URL } from '@/App.vue';
import useStructuredData, {
  UseStructuredDataReturn
} from '@/shared/composables/useStructuredData';

export default defineComponent({
  name: 'NotFoundPage',
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const {
      injectStructuredData,
      ejectStructuredData
    }: UseStructuredDataReturn = useStructuredData();
    const structuredData = {
      '@context': 'https://schema.org',
      '@type': 'WebPage',
      name: '404 Page Not Found',
      url: `${SITE_URL}/not-found`,
      breadcrumb: {
        '@type': 'BreadcrumbList',
        itemListElement: [
          {
            '@type': 'ListItem',
            position: 1,
            name: 'Home',
            item: SITE_URL
          }
        ]
      }
    };

    onMounted(() => {
      // Send event
      globalThis.$gtm.trackEvent({
        event: 'error_404',
        category: 'errors',
        action: 'error_404',
        label: 'error 404',
        value: document.location.href,
        noninteraction: true
      });

      useMeta({
        title: root.$i18n.t('meta.not_found.title_tag'),
        url: `${SITE_URL}/not-found`,
        noIndex: true
      });
      injectStructuredData(structuredData);
    });

    onUnmounted(() => {
      ejectStructuredData();
    });

    return {
      ROUTE_LIST_NAMES
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';
</style>
