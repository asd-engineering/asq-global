<template>
  <div class="error-container">
    <div class="bg-container">
      <img
        src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-368,h-267"
        class="bg"
        alt="City background"
      />
    </div>
    <h1>{{ $t('status_pages.server_error.label_header') }}</h1>
    <p class="info">
      {{ $t('status_pages.server_error.label_info') }}
    </p>
    <router-link class="button" :to="{ name: ROUTE_LIST_NAMES.MAIN }">
      {{ $t('status_pages.server_error.button_label_primary') }}
    </router-link>
  </div>
</template>

<script lang="ts">
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import { defineComponent, onMounted } from '@vue/composition-api';
import { useMeta } from '@/shared/composables/useMeta';

export default defineComponent({
  setup() {
    onMounted(() => {
      useMeta({
        noIndex: true
      })
    })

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
