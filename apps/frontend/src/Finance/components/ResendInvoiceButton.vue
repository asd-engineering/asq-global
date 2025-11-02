<template>
  <WMButton
    :straight="!mobile"
    :small="true"
    color="accent"
    :class="[mobile ? 'resend-invoice-btn' : 'verification--button']"
    :disabled="timer > 0"
    :icon-class-name="`${timer > 0 ? '' : 'fa-solid fa-envelope fa-xs'}`"
    @click.prevent="resendInvoice"
  >
    <span v-if="!timer" style="margin-left: 5px">{{
      $t('finance.history.table.resend_button')
    }}</span>
    <span v-else
      >{{ $t('code_verify.button_label_resend_timer') }} 00:{{
        timeZero(timer)
      }}</span
    >
  </WMButton>
</template>
<script lang="ts">
import { defineComponent, SetupContext } from '@vue/composition-api';
import { useResendInvoiceMutation } from '@/generated-types/graphql.types';
import { useResendTimer } from '@/util/hooks';
import { timeZero } from '@/util/filters';

export default defineComponent({
  props: {
    data: {
      type: Object,
      default: () => null
    },
    mobile: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const { timer, startTimer } = useResendTimer(root);
    const { mutate } = useResendInvoiceMutation({});

    const resendInvoice = () => {
      mutate({ invoice_id: props.data.invoice_id }, {});
      startTimer();
    };

    return {
      timer,
      resendInvoice,
      timeZero
    };
  }
});
</script>

<style lang="scss" scoped>
.resend-invoice-btn {
  margin: 15px 0;
}
</style>
