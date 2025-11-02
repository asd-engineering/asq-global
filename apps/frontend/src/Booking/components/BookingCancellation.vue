<template>
  <div class="booking-cancel">
    <div
      v-if="booking"
      class="booking-cancel-button"
      @click="cancelBookingRequest($v.form)"
    >
      <i
        class="fa-solid fa-ban fa-sm"
        :style="{ color: cancelMode === 2 ? '#009FE3' : '#DA3636' }"
      />
      <span style="margin-left: 19px">{{
        cancelMode === 0
          ? $t('booking.details.cancel.actions.cancel_booking')
          : cancelMode === 1
          ? $t('booking.details.cancel.actions.cancel_entire_booking')
          : $t('booking.details.cancel.actions.cancel_changes')
      }}</span>
    </div>
    <WMModal v-model="cancelModal">
      <Access :role="UserRoleState.Vendor">
        <form
          class="booking-cancel-form"
          style="padding: 0 28px 0 28px"
          @submit.prevent="handleSubmit($v.form.$model.reason)"
        >
          <h1>{{ $t('booking.details.cancel.reason.title') }}</h1>
          <p class="booking-cancel__description">
            {{ $t('booking.details.cancel.reason.description') }}
          </p>
          <WMTextArea
            v-model="$v.form.reason.$model"
            data-gtm="booking_cancellation_reason_input"
            class="booking-cancel-form__field"
            :error="$v.form.reason.$error"
            :placeholder="
              $t('booking.details.cancel.reason.field.placeholder')
            "
          />
          <WMButton
            data-gtm="booking_cancellation_button_vendor"
            class="booking-cancel-refund__cancel"
            color="danger"
            :disabled="$v.form.$invalid"
            :icon-class-name="`${
              $v.form.$invalid ? '' : 'fa-solid fa-ban fa-xs'
            }`"
            small
          >
            <span style="margin-left: 5px">{{
              $t('booking.details.cancel.confirmation.cancel')
            }}</span>
          </WMButton>
        </form>
      </Access>
      <Access :role="UserRoleState.Booker">
        <form
          class="booking-cancel-form"
          style="padding: 0 28px 20px 28px"
          @submit.prevent="handleSubmit($v.form.$model.reason)"
        >
          <h1>{{ $t('booking.details.cancel.reason.title') }}</h1>
          <p
            v-if="
              booking.booking_status === BookingStatus.Paid &&
              !isProspectBooking
            "
            class="booking-cancel__description"
          >
            {{
              refund && refund.is_available
                ? $t(
                    'booking.details.cancel.confirmation.description_refunded',
                    {
                      price: currencyFilter(
                        refund.refund_total,
                        refund.refund_currency
                      )
                    }
                  )
                : $t(
                    'booking.details.cancel.confirmation.description_no_refund'
                  )
            }}
          </p>
          <WMTextArea
            v-model="$v.form.reason.$model"
            data-gtm="booking_cancellation_reason_input"
            class="booking-cancel-form__field"
            :error="$v.form.reason.$error || errors.reason"
            :placeholder="
              $t('booking.details.cancel.reason.field.placeholder')
            "
          />
          <WMButton
            data-cy="cancel-booking"
            data-gtm="booking_cancellation_button_booker"
            class="booking-cancel-refund__cancel"
            color="danger"
            :disabled="$v.form.$invalid"
            :icon-class-name="`${
              $v.form.$invalid ? '' : 'fa-solid fa-ban fa-xs'
            }`"
            small
          >
            <span style="margin-left: 5px">{{
              $t('booking.details.cancel.confirmation.cancel')
            }}</span>
          </WMButton>
          <p class="booking-cancel-refund__terms">
            {{ $t('booking.details.cancel.confirmation.terms.description') }}
            <br />
            <router-link
              :to="useGetLocalizedPath(`${HelpdeskRoutes.Main}/general-conditions/terms-of-use`)"
              target="_blank"
            >
              {{ $t('booking.details.cancel.confirmation.terms.actions') }}
            </router-link>
          </p>
        </form>
      </Access>
    </WMModal>
    <WMModal v-model="discardChangesModal" class="modal-cancel-changes">
      <h1>
        {{ $t('booking.details.cancel.discard_changes.title') }}
      </h1>
      <p class="booking-cancel-accept-description">
        {{ $t('booking.details.cancel.discard_changes.description') }}
      </p>
      <div class="button-actions-plate">
        <WMButton
          icon-class-name="fa-solid fa-ban fa-xs"
          small
          color="danger"
          @click="handleSubmit('Cancel updates')"
        >
          <span style="margin-left: 5px">
            {{ $t('booking.details.cancel.actions.discard_changes') }}
          </span>
        </WMButton>
        <WMButton
          color="accent"
          icon-class-name="fa-solid fa-arrow-left fa-xs"
          small
          @click.stop="discardChangesModal = false"
        >
          <span style="margin-left: 5px">
            {{ $t('booking.availability.save.confirmation.actions.back') }}
          </span>
        </WMButton>
      </div>
    </WMModal>
    <WMModal v-model="cancelRequestModal" class="modal-cancel-small">
      <h1>
        {{ $t('booking.details.cancel.redirect_to_chat.title') }}
      </h1>
      <p class="booking-cancel-accept-description">
        {{ $t('booking.details.cancel.redirect_to_chat.description') }}
      </p>
      <div class="button-actions-plate">
        <WMButton
          icon-class-name="fa-solid fa-arrow-left fa-xs"
          small
          color="primary"
          @click="createChat"
        >
          <span style="margin-left: 5px">
            {{ $t('booking.details.cancel.redirect_to_chat.actions.proceed') }}
          </span>
        </WMButton>
        <WMButton
          color="accent"
          icon-class-name="fa-solid fa-ban fa-xs"
          small
          @click.stop="cancelRequestModal = false"
        >
          <span style="margin-left: 5px">
            {{ $t('booking.details.cancel.redirect_to_chat.actions.cancel') }}
          </span>
        </WMButton>
      </div>
    </WMModal>
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  ref,
  reactive,
  SetupContext
} from '@vue/composition-api';
import {
  Booking,
  BookingStatus,
  Space,
  SupportChatDocument,
  useCancelBookingMutation,
  useIsRefundQuery,
  UserRoleState,
  UserEventPermission
} from '@/generated-types/graphql.types';
import { Validation, validationMixin } from 'vuelidate';
import { required } from 'vuelidate/lib/validators';
import Access from '@/components/Access.vue';
import { currencyFilter } from '@/util/templateFilters';
import { ServerErrors } from '@/util/graphql';
import {
  useUserDetailsCompleted,
  UseUserDetailsCompletedType
} from '@/shared/composables/useUserDetailsCompleted';
import { ChatRoutes } from '@/Chat/chat.const';
import {
  PRE_SAVE_ACTION_TYPES,
  preSaveAction,
  resetPreSaveAction
} from '@/util/preSaveActions';
import { saveCurrentPath } from '@/util/utils';
import { apolloClient } from '@/main';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { BookingRoutes } from '@/Booking/booking.const';
import { HelpdeskRoutes } from '@/Helpdesk/helpdesk.const';

export default defineComponent({
  components: {
    Access
  },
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
      default: () => {}
    },
    cancelMode: {
      type: Number,
      default: 0
    }
  },
  setup(props: any, context: SetupContext) {
    const { emit, root } = context;
    const form = ref({
      reason: ''
    });

    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);
    const hasPermissionToCancelPaidBookings = computed<boolean>(
      () =>
        user.value?.event_permissions[
          UserEventPermission.AllowedToCancelPaidBookingsAsVendor
        ] || false
    );

    const { performAccountFlowAction }: UseUserDetailsCompletedType =
      useUserDetailsCompleted(root);

    const createChat = (): void => {
      if (performAccountFlowAction.value) {
        preSaveAction({
          type: PRE_SAVE_ACTION_TYPES.CHAT,
          space: props.booking.space,
          chatType: null
        });
        saveCurrentPath(root.$route.fullPath.slice(1));
        performAccountFlowAction.value(UserRoleState.Vendor);
        return;
      }

      // Send event
      globalThis.$gtm.trackEvent({
        event: 'space_chat_opened',
        category: 'consideration',
        action: 'chat_opened',
        label: undefined,
        value: props.booking.space.space_name || '',
        noninteraction: false
      });

      openChat(props.booking.space)();
    };

    const openChat = (space: Space) => {
      resetPreSaveAction();
      return async () => {
        const { data, errors } = await apolloClient.query({
          query: SupportChatDocument,
          variables: { id: space.space_id, chatEventName: null },
          fetchPolicy: 'no-cache'
        });
        if (!errors && data?.get_chat) {
          globalThis.$router.push(
            useGetLocalizedPath(
              `${ChatRoutes.CHAT}/${data.get_chat.channel_id}`
            )
          );
        }
      };
    };

    const isProspectBooking = computed(() => {
      return props.booking?.booking_meta?.is_prospect_booking || false;
    });

    const { mutate: cancelBookingMutation } = useCancelBookingMutation({});
    const cancelModal = ref<boolean>(false);
    let cancelRequestModal = ref<boolean>(false);
    let discardChangesModal = ref<boolean>(false);
    const errors = reactive<{ reason: any }>({
      reason: ''
    });
    const { result } = useIsRefundQuery(
      { booking_id: props.booking?.booking_id! },
      { enabled: !!props.booking?.booking_id }
    );
    const cancelBookingRequest = (form?: Validation): void => {
      if (
        user.value?.account_state === UserRoleState.Booker &&
        props.cancelMode === 2
      ) {
        discardChangesModal.value = true;
      } else if (
        !hasPermissionToCancelPaidBookings.value &&
        !props.booking.is_afterpay_requested &&
        props.booking.booking_meta?.coupon?.discount_percentage !== 100 &&
        !props.booking.booking_meta?.is_prospect_booking &&
        props.booking.booking_status === BookingStatus.Paid &&
        user.value?.account_state === UserRoleState.Vendor
      ) {
        cancelRequestModal.value = true;
      } else {
        form?.$reset();
        cancelModal.value = true;
      }
    };

    const refund = computed(() => {
      if (!+props.booking?.order?.order_total) {
        return {};
      }

      return result.value?.check_refund;
    });

    const handleSubmit = async (reason: string) => {
      const onlyUpdates = props.cancelMode === 2;
      const bookingToCancelId =
        props.cancelMode === 1
          ? props.booking?.origin.booking_id
          : props.booking?.booking_id;
      const bookingToRedirectId = props.cancelMode
        ? props.booking?.origin?.booking_id
        : props.booking?.booking_id;
      if (bookingToCancelId) {
        await cancelBookingMutation(
          { id: bookingToCancelId, reason, onlyUpdates },
          {}
        )
          .then(() => {
            if (props.cancelMode) {
              globalThis.$router.push(
                useGetLocalizedPath(
                  `${BookingRoutes.BOOKINGS}/${bookingToRedirectId}`
                )
              );
            } else {
              emit('cancelled');
            }
          })
          .catch(({ graphQLErrors }) => {
            if (graphQLErrors) {
              const graphQLError = ServerErrors.extractGQLError(graphQLErrors);
              if (graphQLError?.error?.key === 'code_injection') {
                errors.reason = root.$i18n.t(
                  'common.errors.code_injection'
                ) as string;
              } else {
                console.log(graphQLError);
              }
            }
          });
        cancelModal.value = false;
        discardChangesModal.value = false;
      }
    };

    return {
      cancelRequestModal,
      cancelModal,
      discardChangesModal,
      errors,
      form,
      hasPermissionToCancelPaidBookings,
      isProspectBooking,
      refund,
      BookingStatus,
      HelpdeskRoutes,
      UserRoleState,
      cancelBookingRequest,
      createChat,
      currencyFilter,
      handleSubmit,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-cancel {
  &-button {
    padding: 9px 0;
    display: flex;
    align-items: center;
    justify-content: flex-start;
    cursor: pointer;
    font-size: 18px;
    word-break: break-all;
    border-bottom: var.$border-1-dark-4;
  }
  &__description {
    @include mixins.font-18px-24lh-Regular;
    color: var.$dark-2;
    margin-top: 10px;
    white-space: pre-line;
  }

  &-refund {
    text-align: center;
    padding: 0 20px;

    &__cancel {
      margin: 20px auto;
    }

    &__terms {
      @include mixins.font-14px-20lh-Regular;
      color: var.$dark-2;
    }
  }

  &-form {
    text-align: center;
    word-break: break-word;

    h1 {
      white-space: pre-line;
    }
    &__field {
      margin: {
        top: 30px;
        bottom: 12px;
      }
    }
  }
  .booking-cancel__accept_description {
    text-align: center;
  }

  .modal-cancel-small {
    padding: 0 40px;
    h1,
    p {
      text-align: center;
      word-break: break-word;
    }
    .button-actions-plate {
      display: flex;
      justify-content: center;
      margin-top: 28px;
      .ui-button {
        width: 100%;
        &:first-child {
          margin-right: 16px;
        }
        @media (max-width: 540px) {
          width: auto;
        }
      }
    }
  }
  .modal-cancel-changes::v-deep {
    h1,
    p {
      text-align: center;
      word-break: break-word;
    }
    .modal__popup {
      padding: 47px 40px 36px 40px;
    }
    .button-actions-plate {
      display: flex;
      justify-content: center;
      margin-top: 28px;
    }
    .ui-button {
      width: 194px;
      &:first-child {
        margin-right: 16px;
      }
    }
    @media (max-width: 490px) {
      .button-actions-plate {
        flex-direction: column;
      }
      button {
        &:first-child {
          margin: 0 0 16px !important;
        }
      }
    }
  }
}
</style>
