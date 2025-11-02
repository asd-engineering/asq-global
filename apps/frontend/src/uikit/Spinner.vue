<template>
  <div class="preloader">
    <div class="spinner"></div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

@keyframes spin {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(360deg);
  }
}
.preloader {
  width: 100%;
  min-height: 300px;
  display: flex;
  align-items: center;

  .spinner {
    margin-left: 5px;
    padding: 5px;
    border: 5px solid var.$dark-7;
    border-top: 5px solid var.$blue-1;
    border-radius: 50%;
    animation: spin 2s linear infinite;
  }
}
</style>
