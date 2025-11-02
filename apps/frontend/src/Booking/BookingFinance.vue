<template>
  <main class="booking-finance">
    <router-link
      v-if="$mq && !$mq.phone"
      :to="
        useGetLocalizedPath(
          `${BookingRoutes.BOOKINGS}/${$route.params.bookingId}`
        )
      "
    >
      <BackButton />
    </router-link>
    <h1>
      {{ $t('finance.title') }}
    </h1>
    <Access :role="UserRoleState.Vendor">
      <section class="booking-finance__section">
        <h2>{{ $t('finance.booking.payouts.title') }}</h2>
        <FinanceTable
          :loading="loading"
          :columns="payoutColumns"
          :value="finances.payouts"
        />
      </section>
    </Access>
    <section class="booking-finance__section">
      <h2>{{ $t('finance.booking.proofs.title') }}</h2>
      <FinanceTable
        :loading="loading"
        :columns="invoiceColumns"
        :value="finances.proofs"
      />
    </section>
    <section class="booking-finance__section">
      <h2>{{ $t('finance.booking.invoices.title') }}</h2>
      <FinanceTable
        :loading="loading"
        :columns="invoiceColumns"
        :value="finances.invoices"
      />
    </section>
    <section class="booking-finance__section">
      <h2>{{ $t('finance.booking.refunds.title') }}</h2>
      <FinanceTable
        :loading="loading"
        :columns="refundColumns"
        :value="finances.refunds"
      />
    </section>
  </main>
</template>

<script lang="ts">
import { computed, defineComponent, SetupContext } from '@vue/composition-api';
import FinanceTable from '@/Finance/components/FinanceTable.vue';
import i18n from '@/i18n/i18n-setup';
import {
  useBookingFinanceQuery,
  UserRoleState
} from '@/generated-types/graphql.types';
import BackButton from '@/components/BackButton.vue';
import { BookingRoutes } from '@/Booking/booking.const';
import groupBy from 'lodash/groupBy';
import Access from '@/components/Access.vue';
import { currencyFilter } from '@/util/templateFilters';
import { useGetLocalizedPath } from '@/util/globalHelpers';

export default defineComponent({
  components: {
    FinanceTable,
    BackButton,
    Access
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const { result, loading } = useBookingFinanceQuery(
      () => ({
        bookingId: +root.$route.params.bookingId
      }),
      { fetchPolicy: 'cache-and-network' }
    );

    const finances = computed(() => {
      const history = groupBy(
        result?.value?.get_booking_invoices_history,
        invoice => invoice?.invoice_type
      );
      return {
        proofs: history?.PROOF_OF_PAYMENT?.map(item => ({
          created: new Date(),
          invoice_id: item?.invoice_id,
          host: (item?.order?.vendor.first_name || '').concat(
            ' ',
            item?.order?.vendor.last_name || ''
          ),
          invoiced:
            // Workaround: if total paid == service fee, it means it was a post payment order
            // To get the post payment status we need the booking object which is not present here
            item?.order?.service_fee_total === item?.order?.total_paid
              ? item?.order?.service_fee_total
              : item?.order?.order_total,
          paid: item?.order?.total_paid
        })),
        invoices: history?.INVOICE?.map(item => ({
          created: new Date(),
          invoice_id: item?.invoice_id,
          host: (item?.order?.vendor.first_name || '').concat(
            ' ',
            item?.order?.vendor.last_name || ''
          ),
          invoiced:
            // Workaround: if total paid == service fee, it means it was a post payment order
            // To get the post payment status we need the booking object which is not present here
            item?.order?.service_fee_total === item?.order?.total_paid
              ? item?.order?.service_fee_total
              : item?.order?.order_total,
          paid: item?.order?.total_paid
        })),
        refunds: history?.REFUND?.map(item => ({
          created: new Date(),
          invoice_id: item?.invoice_id,
          refund: item?.order?.refunded_total,
          status: item?.payout_status
        })),
        payouts: history?.PAYOUT?.map(item => ({
          created: new Date(),
          invoice_id: item?.invoice_id,
          payout: item?.order?.order_total - item?.order?.service_fee_total,
          status: item?.payout_status
        }))
      };
    });

    const invoiceColumns = computed(() => {
      return [
        {
          name: 'created',
          label: i18n.t('finance.history.table.columns.created'),
          sortable: true,
          customElement: 'date'
        },
        {
          name: 'invoice_id',
          label: i18n.t('finance.history.table.columns.invoice'),
          sortable: true
        },
        {
          name: 'host',
          label: i18n.t('finance.history.table.columns.host'),
          sortable: true
        },
        {
          name: 'invoiced',
          label: i18n.t('finance.history.table.columns.invoiced'),
          sortable: true,
          format: data => currencyFilter(data)
        },
        {
          name: 'paid',
          label: i18n.t('finance.history.table.columns.paid'),
          sortable: true,
          format: data => currencyFilter(data)
        },
        {
          name: 'actions',
          label: i18n.t('finance.history.table.columns.resend_invoice'),
          sortable: false,
          customElement: 'actions'
        }
      ];
    });

    const refundColumns = computed(() => {
      return [
        {
          name: 'created',
          label: i18n.t('finance.history.table.columns.created'),
          sortable: true,
          customElement: 'date'
        },
        {
          name: 'invoice_id',
          label: i18n.t('finance.history.table.columns.invoice'),
          sortable: true
        },
        {
          name: 'refund',
          label: i18n.t('finance.history.table.columns.refund'),
          sortable: true,
          format: data => currencyFilter(data)
        },
        {
          name: 'status',
          label: i18n.t('finance.history.table.columns.status'),
          sortable: true,
          customElement: 'status'
        },
        {
          name: 'actions',
          label: i18n.t('finance.history.table.columns.resend_invoice'),
          sortable: false,
          customElement: 'actions'
        }
      ];
    });

    const payoutColumns = computed(() => {
      return [
        {
          name: 'created',
          label: i18n.t('finance.history.table.columns.created'),
          sortable: true,
          customElement: 'date'
        },
        {
          name: 'invoice_id',
          label: i18n.t('finance.history.table.columns.invoice'),
          sortable: true
        },
        {
          name: 'payout',
          label: i18n.t('finance.history.table.columns.amount'),
          sortable: true,
          format: data => currencyFilter(data)
        },
        {
          name: 'status',
          label: i18n.t('finance.history.table.columns.status'),
          sortable: true,
          customElement: 'status'
        }
      ];
    });

    return {
      finances,
      loading,
      invoiceColumns,
      payoutColumns,
      refundColumns,
      BookingRoutes,
      UserRoleState,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-finance {
  padding: 0 40px;
  @media #{var.$small} {
    padding: 0;
  }
  h1 {
    display: flex;
    align-items: center;
    justify-content: flex-start;
    margin-bottom: 16px;

    @media #{var.$small} {
      @include mixins.font-20px-24lh-Bold;
      justify-content: space-between;
    }
    .ui-label {
      margin-left: 8px;
    }
  }
  &__section {
    margin-bottom: 28px;
  }
  h2 {
    color: var.$dark-3;
    margin-bottom: 16px;
  }

  .finance-table {
    width: 100%;
    &__item {
      &--mobile {
        list-style: none;
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        padding: 16px 0;
        border-bottom: var.$border-1-dark-4;

        p {
          margin: 0;
        }
      }
    }
    &__date-item {
      &--mobile {
        @include mixins.font-12px-16lh-Regular;
        color: var.$dark-2;
        margin-bottom: 12px;
      }
    }
    &__host {
      margin-bottom: 12px;
      &-title {
        @include mixins.font-12px-16lh-Regular;
        color: var.$dark-3;
      }
      &-name {
        @include mixins.font-14px-20lh-Regular;
        font-weight: 500;
        color: var.$dark-1;
      }
    }
    &-items {
      display: flex;
      align-items: flex-start;
      justify-content: flex-start;
      &__item {
        list-style: none;
        margin-right: 30px;
        &-title {
          @include mixins.font-12px-16lh-Regular;
          color: var.$dark-3;
        }
        &-data {
          @include mixins.font-14px-20lh-Regular;
          color: var.$dark-1;
        }
      }

      @media #{var.$small} {
        flex-wrap: wrap;
        justify-content: space-between;
      }

      @media (max-width: 680px) {
        width: 100%;
        &__item {
          flex: 0 0 auto;
          margin: 0;
        }
      }

      @media #{var.$small-s} {
        &__item {
          flex: 0 0 35%;
          margin: 5px 0;
        }
      }
    }
    &::v-deep {
      .status-slot {
        @include mixins.font-12px-18lh-Bold-Upper;
        width: 107px;
        text-align: center;
        border-radius: 4px;
        padding: 5px 9px;
        &.transferred {
          background-color: var.$green-3;
        }
        &.review {
          background-color: var.$blue-4;
        }
        &.pending {
          background-color: var.$yellow-2;
        }
      }
      .booking-id-slot {
        @include mixins.font-14px-20lh-Medium;
        width: 96px;
        text-align: center;
        padding: 5px 9px;
        border-radius: 4px;
        border: var.$border-1-dark-4;
      }
      tbody {
        @include mixins.font-14px-20lh-Regular;
        tr {
          border-bottom: var.$border-1-dark-4;
        }
        tr td {
          padding: 15px 5px;
        }
      }
      .header-item {
        cursor: pointer;
        color: var.$dark-3;
        &:nth-of-type(1) {
          width: 25%;
        }
        &:nth-of-type(2) {
          width: 15%;
        }
        &:last-child {
          width: 20%;
        }
      }
      .th-wrapper {
        cursor: pointer;
        color: var.$dark-3;
      }

      .header-item .th-wrapper {
        @include mixins.font-12px-18lh-Bold-Upper;
        display: flex;
        flex-wrap: wrap;
        width: 100%;
        height: 100%;
        padding: 0 5px;
      }

      .header-item .th-wrapper .arrows-wrapper {
        display: flex;
        flex-direction: column;
        margin-left: 10px;
        justify-content: space-evenly;
      }

      .header-item .th-wrapper .arrows-wrapper.centralized {
        justify-content: center;
      }

      .arrow {
        width: 0;
        height: 0;
        border-left: 3px solid transparent;
        border-right: 3px solid transparent;
      }

      .arrow.up {
        border-bottom: var.$border-3-dark-7;
      }

      .arrow.down {
        border-top: var.$border-3-dark-7;
      }

      .not-found {
        text-align: center;
        padding: 30px 0;
      }
    }
  }
}
</style>
