<template>
  <div class="verification-wrapper">
    <div class="email-verified">
      <!-- eslint-disable vue/no-v-html -->
      <h1 v-html="$t('email_verified.label_header')" />
      <!-- eslint-enable -->
      <span class="email">{{ verifiedEmail }}</span>
      <img
        src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-368,h-267"
        alt="email-verified"
        loading="lazy"
      />
      <WMButton
        straight
        icon-class-name="fa-solid fa-arrow-right fa-lg"
        @click="continueAfterConfirmation"
      >
        <span style="margin-left: 5px">{{
          $t('email_verified.continue')
        }}</span>
      </WMButton>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { AccountState } from '@/generated-types/graphql.types';
import { redirectUserToPrev } from '@/Authentication/utils/user';
import { useGetLocalizedPath } from '@/util/globalHelpers';

export default defineComponent({
  props: {
    verifiedEmail: {
      type: String,
      default: ''
    },
    user: {
      type: Object as any,
      default: null
    }
  },
  setup(props) {
    const continueAfterConfirmation = (): void => {
      if (
        props.user?.account_state === AccountState.Vendor &&
        !props.user?.organisation_id
      ) {
        globalThis.$router.push(
          useGetLocalizedPath('vendor/onboarding/organisation-details')
        );
        return;
      }
      if (props.user?.account_state === AccountState.Booker) {
        redirectUserToPrev();
        return;
      }

      globalThis.$router.replace({ query: { authPopup: undefined } });
    };

    return {
      continueAfterConfirmation
    };
  }
});
</script>
