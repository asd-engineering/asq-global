<template>
  <div :class="{ container: true, 'without-header': $route.meta.hideHeader }">
    <HeaderBlock />
    <div
      :class="{
        'main-wrapper': !$route.meta.noFrame,
        'mobile-full-width': $route.meta.mobileFullWidth,
        'container-max-width': $route.meta.maxWidthContainer,
        'full-width': $route.meta.fullWidth,
        'no-padding': $route.meta.noPadding,
        'full-height': $route.meta.fullHeight,
        center: $route.meta.center
      }"
    >
      <router-view />
    </div>
    <FooterBlock v-if="!$route.meta.noFooter" />
    <AuthenticationPopupManager />
  </div>
</template>

<script lang="ts">
import HeaderBlock from '@/layouts/Header.vue';
import FooterBlock from '@/shared/modules/footer/Footer.vue';
import { defineComponent } from '@vue/composition-api';
import AuthenticationPopupManager from '@/Authentication/AuthenticationPopupManager.vue';

export default defineComponent({
  components: {
    HeaderBlock,
    FooterBlock,
    AuthenticationPopupManager
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/grid';

.container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;

  .container-max-width {
    width: 100%;
    max-width: 1280px;
    box-sizing: border-box;

    @media #{var.$medium} {
      max-width: 728px;
    }

    @media #{var.$small-m} {
      max-width: 568px;
    }

    @media #{var.$small-s} {
      max-width: 100%;
    }
  }

  &.without-header {
    .main-wrapper {
      margin: 0 auto;
    }
  }
  .main-header {
    position: fixed;
    width: 100%;
    top: 0;
    z-index: 1;
  }
  .main-wrapper {
    margin-top: 100px;
    padding: 0 12px 44px;
    flex: 1;

    &.full-width {
      width: 100%;
    }

    &.center {
      margin: 80px auto 0;
    }

    &.full-height {
      display: flex;
      height: 100%;
    }

    @media #{var.$small} {
      padding: grid.$small-container-padding;
      overflow: hidden;
    }

    @media #{var.$medium} {
      padding: grid.$medium-container-padding;
    }

    &.no-padding {
      padding: 0 !important;
    }
  }
}
</style>
