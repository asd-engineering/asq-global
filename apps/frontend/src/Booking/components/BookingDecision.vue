<template>
  <section v-if="booking" class="booking-decision">
    <header>
      <h3 class="booking-decision__heading">
        {{ $t('booking.manual.request.summary.actions.decision_block_header') }}
      </h3>
      <p>
        {{
          $t('booking.manual.request.summary.actions.decision_block_otherwise')
        }}
      </p>
    </header>
    <div class="booking-decision-actions">
      <WMButton
        straight
        color="accent"
        icon-class-name="fa-solid fa-ban fa-lg"
        @click="reject($v.form)"
      >
        <span style="margin-left: 5px">{{
          $t('booking.manual.request.summary.actions.decline_button')
        }}</span>
      </WMButton>
      <WMButton
        straight
        icon-class-name="fa-solid fa-check fa-lg"
        @click="approve"
      >
        <span style="margin-left: 5px">{{
          $t(
            `booking.manual.request.summary.actions.${
              booking.space.is_prospect ? 'claim' : 'accept'
            }_button`
          )
        }}</span>
      </WMButton>
    </div>
    <WMModal
      v-model="prospectDeclineConfirmationModalVisible"
      class="prospect-decline-confirmation-modal"
    >
      <h2 class="prospect-decline-confirmation-modal_title">
        {{
          $t(
            'booking.details.cancel.confirmation.choose_prospect_cancellation_method'
          )
        }}
      </h2>
      <div class="prospect-decline-confirmation-modal_buttons">
        <WMButton
          color="accent"
          icon-class-name="fa-solid fa-xmark fa-lg"
          type="button"
          @click="onProspectRequestOptOut"
        >
          <span style="margin-left: 5px">{{
            $t('booking.details.cancel.confirmation.decline_and_opt_out')
          }}</span>
          <BookingTimeline />
        </WMButton>
        <WMButton
          icon-class-name="fa-solid fa-ban fa-lg"
          type="button"
          @click="onProspectRequestDecline"
        >
          <span style="margin-left: 5px">{{
            $t('booking.details.cancel.confirmation.decline_and_keep_receiving')
          }}</span>
        </WMButton>
      </div>
    </WMModal>
    <WMModal v-model="cancelModal">
      <form
        class="booking-decision-form"
        @submit.prevent="handleSubmit($v.form.reason.$model)"
      >
        <h1>{{ $t('booking.details.cancel.reason.title') }}</h1>
        <p class="booking-decision-form__description">
          {{ $t('booking.details.cancel.reason.description') }}
        </p>
        <WMTextArea
          v-model="$v.form.reason.$model"
          data-gtm="booking_decline_reason_input"
          class="booking-decision-form__field"
          :error="$v.form.reason.$error"
          :placeholder="
            $t(
              'booking.details.cancel.reason.field.decline_placeholder'
            )
          "
        />
        <WMButton
          data-gtm="booking_decline_button"
          class="booking-decision-form__cancel"
          color="danger"
          :disabled="$v.form.$invalid"
          type="submit"
          small
          :icon-class-name="$v.form.$invalid ? '' : 'fa-solid fa-ban fa-lg'"
        >
          <span :style="$v.form.$invalid ? '' : 'margin-left: 5px'">{{
            $t('booking.manual.request.summary.actions.decline_button')
          }}</span>
        </WMButton>
      </form>
    </WMModal>
  </section>
</template>

<script lang="ts">
import { defineComponent, ref } from '@vue/composition-api';
import {
  Booking,
  useApproveBookingMutation,
  useRejectBookingMutation
} from '@/generated-types/graphql.types';
import { Validation, validationMixin } from 'vuelidate';
import { required } from 'vuelidate/lib/validators';

export default defineComponent({
  mixins: [validationMixin],
  validations: {
    form: {
      reason: {
        required
      }
    }
  },
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    }
  },
  setup(props, { emit }) {
    const form = ref({
      reason: ''
    });
    const { mutate: approveMutation } = useApproveBookingMutation({});
    const { mutate: rejectMutation } = useRejectBookingMutation({});
    const cancelModal = ref<boolean>(false);
    const prospectDeclineConfirmationModalVisible = ref<boolean>(false);
    const optedOutAsProspect = ref<boolean>(false);

    const approve = () => {
      approveMutation({ id: props.booking.booking_id }, {}).then(() => {
        emit('approved');
      });
    };
    const reject = (form?: Validation): void => {
      form?.$reset();

      if (props.booking?.space?.is_prospect) {
        prospectDeclineConfirmationModalVisible.value = true;
        cancelModal.value = false;
      } else {
        cancelModal.value = true;
        prospectDeclineConfirmationModalVisible.value = false;
      }
    };

    const handleSubmit = async (reason: string) => {
      await rejectMutation(
        {
          id: props.booking?.booking_id,
          reason,
          optedOutAsProspect: optedOutAsProspect.value
        },
        {}
      ).then(() => {
        emit('declined');
        cancelModal.value = false;
      });
    };

    /**
     * When user clicks on "Decline and opt out from future requests" button.
     * Booking gets declined and the space is marked as "not available" for future requests.
     */
    const onProspectRequestOptOut = (): void => {
      prospectDeclineConfirmationModalVisible.value = false;
      cancelModal.value = true;
      optedOutAsProspect.value = true;
      return;
    };

    /**
     * When user clicks on "Decline and keep receiving requests" button.
     * Booking gets declined and the space is marked as "available" for future requests.
     */
    const onProspectRequestDecline = (): void => {
      prospectDeclineConfirmationModalVisible.value = false;
      cancelModal.value = true;
      return;
    };

    return {
      cancelModal,
      form,
      prospectDeclineConfirmationModalVisible,
      approve,
      handleSubmit,
      onProspectRequestDecline,
      onProspectRequestOptOut,
      reject
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.prospect-decline-confirmation-modal {
  &_title {
    text-align: center;
    margin-bottom: 20px;
  }

  &_buttons {
    display: flex;
    flex-direction: row;
    gap: 15px;

    @media #{var.$small} {
      flex-direction: column;
      align-items: center;

      button {
        max-width: 300px;
      }
    }
  }
}

.booking-decision {
  padding: 20px;
  border: 2px solid rgba(var.$blue-1, 0.1);
  border-radius: 4px;
  animation: move 2s infinite;

  @keyframes move {
    50% {
      box-shadow: 0 0 15px rgba(var.$blue-1, 0.3);
    }
  }

  &-form {
    padding: 0 28px 0 28px;
    text-align: center;
    word-break: break-word;

    h1 {
      white-space: pre-line;
    }

    &__description {
      @include mixins.font-18px-24lh-Regular;
      color: var.$dark-2;
      margin-top: 10px;
      white-space: pre-line;
    }
    &__field {
      margin: {
        top: 30px;
        bottom: 12px;
      }
    }
    &__cancel {
      text-align: center;
      padding: 0 20px;
      margin: 20px auto;
    }
  }

  header {
    margin-bottom: 16px;
    h3 {
      @include mixins.font-20px-26lh-Regular;
      margin-bottom: 5px;
    }
    p {
      @include mixins.font-16px-22lh-Regular;
      color: var.$dark-2;
    }
  }
  &-actions {
    display: flex;
    & > button {
      flex-shrink: inherit;

      &:first-child {
        margin-right: 12px;
      }
    }
  }
}
</style>
