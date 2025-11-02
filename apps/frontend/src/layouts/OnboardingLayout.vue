<template>
  <div class="onboarding">
    <div class="onboarding-wrapper">
      <router-view />
    </div>
  </div>
</template>

<script lang="ts">
import { computed, defineComponent, onUnmounted } from '@vue/composition-api';
import EventBus from '@/shared/services/eventBus';
import useStructuredData, {
  UseStructuredDataReturn
} from '@/shared/composables/useStructuredData';

export default defineComponent({
  setup() {
    const {
      injectStructuredData,
      ejectStructuredData
    }: UseStructuredDataReturn = useStructuredData();

    EventBus.$on('onBreadcrumbsReady', data => {
      injectStructuredData({
        '@context': 'https://schema.org',
        ...data
      });
    });

    onUnmounted(() => {
      ejectStructuredData();
    });
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';

.onboarding-wrapper {
  margin-top: 62px;
  @media #{var.$small} {
    margin-top: 0;
  }
}
</style>
