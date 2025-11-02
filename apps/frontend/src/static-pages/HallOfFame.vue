<template>
  <div class="error-container">
    <div class="bg-container">
      <img
        src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-368,h-267"
        class="bg"
        alt="Under construction image"
      />
    </div>
    <h1>{{ $t('status_pages.coming_soon.label_header') }}</h1>
    <p class="info">
      {{ $t('status_pages.coming_soon.label_info') }}
    </p>
    <WMButton
      class="button"
      icon-class-name="fa-solid fa-arrow-left fa-lg"
      @click="back"
    >
      <span style="margin-left: 5px">{{
        $t('status_pages.coming_soon.button_label_primary')
      }}</span>
    </WMButton>
  </div>
</template>

<script lang="ts">
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import { defineComponent, onMounted } from '@vue/composition-api';
import { useMeta } from '@/shared/composables/useMeta';

export default defineComponent({
  name: 'ComingSoon',
  setup() {
    const back = async () => {
      globalThis.$router.back();
    };

    onMounted(() => {
      // Send event
      globalThis.$gtm.trackEvent({
        event: 'coming_soon',
        category: 'errors',
        action: 'coming_soon',
        label: 'error coming_soon',
        value: document.location.href,
        noninteraction: true
      });

      useMeta({
        noIndex: true
      });
    });

    return {
      ROUTE_LIST_NAMES,
      back
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';
</style>
