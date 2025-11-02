<template>
  <div class="verification-wrapper">
    <div class="phone-verified">
      <!-- eslint-disable vue/no-v-html -->
      <h1 v-html="$t('phone_verified.label_header')" />
      <!-- eslint-enable -->
      <span class="phone">{{ verifiedPhone }}</span>
      <img
        src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-368,h-267"
        alt="phone-verified"
        loading="lazy"
      />
      <WMButton
        :straight="true"
        icon-class-name="fa-solid fa-check fa-lg"
        @click="continueAfterConfirmation"
      >
        <span style="margin-left: 5px">
          {{ $t('phone_verified.continue') }}
        </span>
      </WMButton>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, SetupContext } from '@vue/composition-api';
import { redirectUserToPrev } from '@/Authentication/utils/user';

export default defineComponent({
  props: {
    verifiedPhone: {
      type: String,
      default: ''
    }
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const continueAfterConfirmation = () => {
      globalThis.$router.replace({
        query: { ...root.$route.query, authPopup: undefined }
      });
      redirectUserToPrev(true);
    };

    return {
      continueAfterConfirmation
    };
  }
});
</script>
