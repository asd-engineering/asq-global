<template>
  <router-link data-gtm="header_logo_link" :to="link">
    <div class="logo">
      <img src="/img/common/logo_sm.svg" alt="ASQ Global Logo">
    </div>
  </router-link>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  props: {
    link: {
      type: String,
      default: ''
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.logo {
  width: 123px;
  height: 24px;
  margin: 0 8px;
  img {
    width: 100%;
    height: 100%;
    background-size: cover;
  }

  @media #{var.$x-large} {
    margin: 0;
  }
}
</style>
