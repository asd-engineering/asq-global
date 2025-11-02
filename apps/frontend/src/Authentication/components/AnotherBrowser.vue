<template>
  <div class="verification-wrapper">
    <div class="another-browser">
      <!-- eslint-disable vue/no-v-html -->
      <h1 v-html="$t('another_browser.label_header')" />
      <!-- eslint-enable -->
      <p class="another-browser--info">
        {{ $t('another_browser.label_info') }}
      </p>
      <img
        src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-368,h-267"
        alt="logged-in-with-another-browser"
        loading="lazy"
      />
      <WMButton
        straight
        icon-class-name="fa-solid fa-arrow-right fa-lg"
        @click="continueWithThisBrowser"
      >
        <span style="margin-left: 5px">{{
          $t('another_browser.continue')
        }}</span>
      </WMButton>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { AccountState } from '@/generated-types/graphql.types';

export default defineComponent({
  props: {
    user: {
      type: Object as any,
      default: null
    }
  },
  setup(props) {
    const continueWithThisBrowser = (): void => {
      if (
        props.user?.account_state === AccountState.Vendor &&
        !props.user?.organisation_id
      ) {
        globalThis.$router.push(
          useGetLocalizedPath('vendor/onboarding/organisation-details')
        );

        return;
      }

      globalThis.$router.replace({ query: { authPopup: undefined } });
      globalThis.$router.go(); // Reload the page
    };

    return {
      continueWithThisBrowser
    };
  }
});
</script>
