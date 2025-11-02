<template>
  <ModalPopup v-if="value" v-scroll-lock="value" @close="$emit('input', false)">
    <h1>
      {{ $tc('customer.space.unpaid_reservation_modal.title', limit) }}
    </h1>
    <div class="modal-result-popup">
      <p class="info">
        {{ $t('customer.space.unpaid_reservation_modal.subtitle') }}
      </p>
      <div class="pending-bookings-selector-wrapper">
        <WMSelect
          v-if="bookingsLoaded"
          v-model="selectedBookingId"
          data-gtm="pending_booking_selector"
          inline
          :dropdown-data="bookings"
          :placeholder="
            $t(
              'customer.space.unpaid_reservation_modal.selector_placeholder'
            )
          "
        />
        <span v-else class="pending-bookings-selector-wrapper__loading">{{
          $t('common.loading')
        }}</span>
      </div>
      <div class="buttons">
        <WMButton
          straight
          color="danger"
          :disabled="!selectedBookingId"
          :icon-class-name="
            !!selectedBookingId ? 'fa-solid fa-arrow-right fa-lg' : ''
          "
          @click="
            $emit('action', selectedBookingId);
            selectedBookingId = undefined;
          "
        >
          <span :style="!!selectedBookingId ? 'margin-left: 5px' : ''">
            {{
              $t('customer.space.unpaid_reservation_modal.action_button_label')
            }}
          </span>
        </WMButton>
        <WMButton
          straight
          color="accent"
          icon-class-name="fa-solid fa-arrow-left fa-lg"
          @click="
            $emit('input', false);
            selectedBookingId = undefined;
          "
        >
          {{
            $t('customer.space.unpaid_reservation_modal.cancel_button_label')
          }}
        </WMButton>
      </div>
    </div>
  </ModalPopup>
</template>

<script lang="ts">
import ModalPopup from '@/shared/components/ModalPopup.vue';
import { defineComponent, ref, reactive, watch } from '@vue/composition-api';
import {
  useAllUserBookingsQuery,
  AllUserBookingsQuery,
  AllUserBookingsQueryVariables,
  BookingStatus
} from '@/generated-types/graphql.types';
import { dateDSTCheck } from '@/util/dates';
import { Undefined } from '@/typings/global';
import { ApolloQueryResult } from 'apollo-client/core/types';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';

export default defineComponent({
  components: {
    ModalPopup
  },
  props: {
    value: {
      type: Boolean,
      default: false
    },
    limit: {
      type: Number,
      default: 1
    }
  },
  setup(props: any) {
    const bookingsQueryOptions = reactive<
      UseQueryOptions<AllUserBookingsQuery, AllUserBookingsQueryVariables>
    >({
      enabled: false
    });
    const {
      refetch,
      onResult
    }: UseQueryReturn<AllUserBookingsQuery, AllUserBookingsQueryVariables> =
      useAllUserBookingsQuery(bookingsQueryOptions);
    const bookings = ref<any[]>([]);
    const bookingsLoaded = ref<boolean>(false);

    /**
     * @description
     * Watcher of the useAllUserBookingsQuery.
     * If the results are still loading, do nothing.
     * When the results are loaded from the server, show the bookings select with options.
     */
    onResult((result: ApolloQueryResult<AllUserBookingsQuery>) => {
      if (result?.loading) return;

      bookings.value =
        result.data?.get_bookings
          .filter(
            booking =>
              booking &&
              booking.booking_status === BookingStatus.Pending &&
              !booking.is_afterpay_requested
          )
          .map(booking => {
            return {
              label: `${booking.space.space_name}, ${dateDSTCheck(
                booking.slot_start,
                globalThis.$timezone,
                'DD-MM-YYYY'
              )} (${dateDSTCheck(
                booking.slot_start,
                globalThis.$timezone,
                'HH:mm'
              )}-${dateDSTCheck(
                booking.slot_end,
                globalThis.$timezone,
                'HH:mm'
              )})`,
              value: booking.booking_id
            };
          }) || [];

      bookingsLoaded.value = true;
    });

    const selectedBookingId = ref<Undefined<number>>(undefined);

    watch(
      () => props.value,
      () => {
        bookingsQueryOptions.enabled = props.value;

        if (props.value && bookingsQueryOptions.enabled) {
          refetch();
        }
      },
      { immediate: true }
    );

    return {
      bookings,
      bookingsLoaded,
      selectedBookingId,
      dateDSTCheck
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.modal-popup ::v-deep {
  .modal {
    width: 420px;
    padding: 47px 0 0 !important;

    p {
      @media #{var.$small} {
        max-width: 250px;
        margin: 0 auto;
      }
    }

    h1 {
      text-align: center;
      @include mixins.font-28px-38lh-Black;
      @media #{var.$small} {
        padding-top: 15px;
      }
    }

    .buttons {
      padding: 28px 0;
      button:first-child {
        margin-bottom: 20px;
      }
      @media #{var.$small} {
        max-width: 200px;
        margin: 0 auto;
      }
    }
  }

  .pending-bookings-selector-wrapper {
    display: flex;
    flex-direction: column;
    justify-content: center;
    @media #{var.$small} {
      max-width: 250px;
      margin: 0 auto;
      padding-top: 10px;
    }

    &__loading {
      text-align: center;
      margin: 20px;
    }
  }

  .ui-select__label {
    text-align: center !important;
  }
}
</style>
