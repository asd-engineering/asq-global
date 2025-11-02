<template>
  <div class="booking-history">
    <h3 class="booking-history-title">
      {{ $t('booking.history.title') }}
    </h3>
    <template v-if="bookingHistory.length">
      <template v-for="history in bookingHistory">
        <Access
          v-if="history.vendorOnly"
          :key="history.name"
          :role="UserRoleState.Vendor"
        >
          <p class="booking-history-item">
            {{
              $tc(`booking.history.status.${history.name}`, userType, {
                time: history.created
              })
            }}
          </p>
        </Access>
        <p v-else :key="history.name" class="booking-history-item">
          {{
            $tc(`booking.history.status.${history.name}`, userType, {
              time: history.created
            })
          }}
        </p>
      </template>
    </template>
    <template v-else>
      <p class="booking-history-empty">
        {{ $t('booking.history.no_history') }}
      </p>
    </template>
  </div>
</template>

<script lang="ts">
import { computed, defineComponent, ref, watch } from '@vue/composition-api';
import { Booking, UserRoleState } from '@/generated-types/graphql.types';
import { isEqual } from 'lodash';
import { unixFormatted } from '@/util/dates';
import useUserRoles, {
  UseUserRolesType
} from '@/shared/composables/useUserRoles';
import Access from '@/components/Access.vue';

type StatusList = {
  [key: string]: {
    type: string[];
    vendorOnly: boolean;
    isPostPayment?: boolean;
  };
};

const statusList: Record<string, StatusList> = {
  paid: {
    type: ['PAID', 'PAID', 'PAID'],
    vendorOnly: false
  },
  payment_pending: {
    type: ['PENDING', 'PENDING', 'PAYMENT_PENDING'],
    vendorOnly: false,
    isPostPayment: false
  },
  post_payment_confirmed: {
    type: ['PENDING', 'PENDING', 'PAYMENT_PENDING'],
    vendorOnly: false,
    isPostPayment: true
  },
  paid_by_vendor: {
    type: ['PASSED', 'PASSED', 'PAID'],
    vendorOnly: true
  },
  passed_and_waits_for_payout: {
    type: ['PASSED', 'PAID', 'PAID'],
    vendorOnly: false
  },
  cancelled_by_host: {
    type: ['CANCELLED', 'CANCELLED', 'CLOSED_BY_HOST'],
    vendorOnly: false
  },
  declined_by_host: {
    type: ['DECLINED', 'DECLINED', 'CLOSED_BY_HOST'],
    vendorOnly: false
  },
  expired: {
    type: ['EXPIRED', 'EXPIRED', 'EXPIRED'],
    vendorOnly: false
  },
  awaits_vendor_payment: {
    type: ['PASSED', 'PASSED', 'PAYMENT_PENDING'],
    vendorOnly: false
  },
  payout_completed: {
    type: ['PASSED', 'PAID', 'PAYOUT_COMPLETED'],
    vendorOnly: true
  },
  cancelled_by_host_with_full_refund: {
    type: ['CANCELLED', 'REFUNDED', 'CLOSED_BY_HOST'],
    vendorOnly: false
  },
  cancelled_by_guest_with_full_refund: {
    type: ['CANCELLED', 'REFUNDED', 'CLOSED_BY_CUSTOMER'],
    vendorOnly: false
  },
  cancelled_by_guest_without_refund: {
    type: ['CANCELLED', 'PAID', 'CLOSED_BY_CUSTOMER'],
    vendorOnly: false
  },
  cancelled_by_guest: {
    type: ['CANCELLED', 'CANCELLED', 'CLOSED_BY_CUSTOMER'],
    vendorOnly: false
  },
  awaits_payout: {
    type: ['PASSED', 'PAID', 'PAYOUT_PENDING'],
    vendorOnly: true
  },
  payment_failed: {
    type: ['PENDING', 'PENDING', 'PAYMENT_FAILED'],
    vendorOnly: false
  },
  payment_failed_vendors: {
    type: ['PASSED', 'PASSED', 'PAYMENT_FAILED'],
    vendorOnly: true
  },
  awaits_confirmation: {
    type: ['PENDING', 'PENDING', 'HOST_APPROVAL'],
    vendorOnly: false
  }
};

export default defineComponent({
  components: { Access },
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    }
  },
  setup(props: any) {
    const bookingHistory = ref([]);
    const roles: UseUserRolesType = useUserRoles();

    watch(
      () => props.booking,
      () => {
        bookingHistory.value = props.booking.booking_history
          .map(el => {
            const status = Object.values(el).slice(0, 3);
            let name = Object.keys(statusList).find(
              key =>
                isEqual(statusList[key].type, status) &&
                (statusList[key].isPostPayment === undefined ||
                  statusList[key].isPostPayment ===
                    props.booking.is_afterpay_requested)
            );
            if (name) {
              return {
                name,
                created: unixFormatted(el.ts_created, 'D MMMM YYYY HH:mm'),
                vendorOnly: statusList[name].vendorOnly
              };
            }
          })
          .filter(el => el);
      },
      { immediate: true, deep: true }
    );

    return {
      bookingHistory,
      userType: computed(() => +roles.value.VENDOR + 1),
      UserRoleState
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-history {
  padding: 40px 40px 20px 60px;
  @media #{var.$medium} {
    padding: 10px 10px 0 30px;
  }

  &-title {
    margin-bottom: 28px;
    margin-left: -20px;
    @include mixins.font-20px-26lh-Regular;
    text-align: center;
  }
  &-item {
    position: relative;
    margin-bottom: 12px;
    padding-bottom: 18px;
    @include mixins.font-16px-22lh-Regular;
    font-weight: 500;
    &:not(:first-of-type)::before {
      position: absolute;
      content: '';
      left: -22px;
      top: 6px;
      height: 9px;
      width: 9px;
      border-radius: 50%;
      background-color: var.$dark-3;
    }
    &:first-of-type::before {
      position: absolute;
      content: '';
      left: -22px;
      top: 6px;
      height: 9px;
      width: 9px;
      border-radius: 50%;
      background-color: var.$blue-1;
    }

    &:not(:last-child)::after {
      position: absolute;
      content: '';
      left: -18px;
      top: 20px;
      height: 90%;
      width: 1px;
      background-color: var.$dark-3;
    }
  }
  &-empty {
    text-align: center;
    margin-left: -20px;
    @include mixins.font-16px-22lh-Regular;
    font-weight: 500;
    color: var.$dark-3;
  }
}
</style>
