<template>
  <div class="page-loading-bar">
    <img src="/img/common/page_loading.svg" alt="page-loading-bar" />
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.page-loading-bar {
  width: 100%;
  text-align: center;
}
</style>
