<template>
  <p class="info">
    {{ $t('signup_email.label_info') }}
    <router-link
      :to="useGetLocalizedPath(`${HelpdeskRoutes.Main}/general-conditions/terms-of-use`)"
      class="link-dark"
      target="_blank"
    >
      {{ $t('signup_email.label_terms_link') }}
    </router-link>
    <a
      href="https://media.asq.global/gallery/assets/legal/asq_cancellation_and_refund_policy_april_2020_NtvQj08HuvB.pdf"
      target="blank"
      class="link-dark"
      >{{ $t('signup_email.label_payments_link') }}</a
    >,
    <a
      href="https://media.asq.global/gallery/assets/legal/asq_privacy_and_cookie_policy_march_2020_bk0YNUXgV.pdf"
      target="blank"
      class="link-dark"
      >{{ $t('signup_email.label_privacy_link') }}</a
    >
  </p>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { HelpdeskRoutes } from '@/Helpdesk/helpdesk.const';

export default defineComponent({
  setup() {
    return {
      HelpdeskRoutes,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.info {
  @include mixins.font-16px-22lh-Regular;
  color: var.$dark-3;
  margin-top: 14px;
  text-align: center;
}
</style>
