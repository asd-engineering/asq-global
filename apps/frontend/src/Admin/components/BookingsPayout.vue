<template>
  <div class="bookings-payout-table">
    <div v-if="dataTable && dataTable.length" class="table-title">
      {{ $tc('admin.records_shown', dataTable.length) }}
    </div>
    <div class="table-wrapper">
      <DataTable
        v-if="dataTable"
        :header-fields="tableLabels"
        :sort-field="tableSettings.sortField"
        :sort="tableSettings.sort"
        :data="dataTable"
        :is-loading="tableSettings.isLoading"
        :css="tableSettings.datatableCSS"
        class="bookings-payout-table"
        :not-found-msg="$t('profile.history_page.no_history')"
        track-by="bookingId"
        @on-update="updateSort"
      >
        <template #bookingIdSlot="props">
          <span>
            {{ props.rowData.bookingId }}
          </span>
        </template>
        <template #venueNameSlot="props">
          <span>
            {{ props.rowData.venueName }}
          </span>
        </template>
        <template #spaceNameSlot="props">
          <span>
            {{ props.rowData.spaceName }}
          </span>
        </template>
        <template #ibanNameSlot="props">
          <span>
            {{ props.rowData.ibanName }}
          </span>
        </template>
        <template #totalPaidSlot="props">
          <span>
            {{ props.rowData.totalPaid }}
          </span>
        </template>
        <template #payoutAmountSlot="props">
          <span>
            {{ props.rowData.payoutAmount }}
          </span>
        </template>
        <template #ibanNumberSlot="props">
          <span>
            {{ props.rowData.ibanNumber }}
          </span>
        </template>
        <template #invoiceNumberSlot="props">
          <span>
            {{ props.rowData.invoiceNumber }}
          </span>
        </template>
        <template #invoiceDateSlot="props">
          <span>
            {{ props.rowData.invoiceDate }}
          </span>
        </template>
        <template #payoutStatusSlot="props">
          <span>
            {{ props.rowData.payoutStatus }}
          </span>
        </template>
        <template #payoutIdSlot="props">
          <span>
            {{ props.rowData.payoutId }}
          </span>
        </template>
        <template #payoutDateSlot="props">
          <span>
            {{ props.rowData.payoutDate }}
          </span>
        </template>
      </DataTable>
    </div>
  </div>
</template>

<script lang="ts">
import DataTable from '@/components/DataTable.vue';
import {
  computed,
  ComputedRef,
  defineComponent,
  ref,
  watch
} from '@vue/composition-api';
import {
  Maybe,
  PayoutBooking,
  PayoutStatus,
  useGetAllPayoutsQuery
} from '@/generated-types/graphql.types';
import { PAYOUT_DATA_TABLE_SETTINGS } from '@/Admin/const';
import i18n from '@/i18n/i18n-setup';
import { orderBy } from 'lodash';
import { Nullable, Undefined } from '@/typings/global';
import { Translation } from '@/typings/general';

const tableLabels: {
  name: string;
  label: Translation;
  sortable: boolean;
  customElement: string;
}[] = [
  {
    name: 'bookingId',
    label: i18n.t('admin.payouts.booking_id'),
    sortable: true,
    customElement: 'bookingIdSlot'
  },
  {
    name: 'venueName',
    label: i18n.t('admin.payouts.venue_name'),
    sortable: true,
    customElement: 'venueNameSlot'
  },
  {
    name: 'spaceName',
    label: i18n.t('admin.payouts.space_name'),
    sortable: true,
    customElement: 'spaceNameSlot'
  },
  {
    name: 'ibanName',
    label: i18n.t('admin.payouts.iban_name'),
    sortable: true,
    customElement: 'ibanNameSlot'
  },
  {
    name: 'totalPaid',
    label: i18n.t('admin.payouts.total_paid'),
    sortable: false,
    customElement: 'totalPaidSlot'
  },
  {
    name: 'payoutAmount',
    label: i18n.t('admin.payouts.payout_amount'),
    sortable: false,
    customElement: 'payoutAmountSlot'
  },
  {
    name: 'ibanNumber',
    label: i18n.t('admin.payouts.iban_number'),
    sortable: false,
    customElement: 'ibanNumberSlot'
  },
  {
    name: 'invoiceNumber',
    label: i18n.t('admin.payouts.invoice_number'),
    sortable: false,
    customElement: 'invoiceNumberSlot'
  },
  {
    name: 'invoiceDate',
    label: i18n.t('admin.payouts.invoice_date'),
    sortable: true,
    customElement: 'invoiceDateSlot'
  },
  {
    name: 'payoutStatus',
    label: i18n.t('admin.payouts.payout_status'),
    sortable: true,
    customElement: 'payoutStatusSlot'
  },
  {
    name: 'payoutId',
    label: i18n.t('admin.payouts.payout_id'),
    sortable: true,
    customElement: 'payoutIdSlot'
  },
  {
    name: 'payoutDate',
    label: i18n.t('admin.payouts.payout_date'),
    sortable: true,
    customElement: 'payoutDateSlot'
  }
];

type DataTableType = {
  bookingId: Undefined<number>;
  venueName: Undefined<string>;
  spaceName: Undefined<string>;
  ibanName: Undefined<string>;
  totalPaid: Undefined<number>;
  payoutAmount: Undefined<number>;
  ibanNumber: Undefined<string>;
  invoiceNumber: Undefined<string>;
  invoiceDate: Undefined<string>;
  payoutStatus: Undefined<PayoutStatus>;
  payoutId: Undefined<number>;
  payoutDate: Undefined<string>;
};

export default defineComponent({
  components: {
    DataTable
  },
  setup() {
    const dataTable = ref<Nullable<DataTableType>>(null);
    const { result } = useGetAllPayoutsQuery();
    const bookingsPayout: ComputedRef<() => Maybe<PayoutBooking>[]> = computed(
      () => result?.value?.all_payouts
    );

    watch(
      () => bookingsPayout.value,
      () => {
        if (bookingsPayout.value) {
          dataTable.value = bookingsPayout.value?.map(payout => ({
            bookingId: payout?.booking_id,
            venueName: payout?.venue_name,
            spaceName: payout?.space_name,
            ibanName: payout?.iban_name,
            totalPaid: payout?.amount_paid,
            payoutAmount: payout?.payout_amount,
            ibanNumber: payout?.iban_number,
            invoiceNumber: payout?.invoice_number,
            invoiceDate: payout?.invoice_date,
            payoutStatus: payout?.payout_status,
            payoutId: payout?.payout_id,
            payoutDate: payout?.payout_date
          }));
        }
      },
      { immediate: true }
    );

    const updateSort = ({ sortField, sort }) => {
      dataTable.value = orderBy(dataTable.value, [sortField], [sort]);
    };

    return {
      bookingsPayout,
      dataTable,
      tableLabels,
      tableSettings: computed(() => PAYOUT_DATA_TABLE_SETTINGS),
      updateSort
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.bookings-payout-table {
  margin-top: 30px;

  .table-title {
    text-align: center;
  }
  .table-wrapper {
    overflow-x: scroll;
  }
  ::v-deep .bookings-payout-table {
    .disabled {
      color: var.$dark-3;
    }
    tbody {
      @include mixins.font-14px-20lh-Regular;
      tr {
        border-bottom: var.$border-1-dark-4;
      }
      tr td {
        padding: 18px 16px 18px 0;
      }
    }
    .header-item {
      cursor: pointer;
      color: var.$dark-3;
    }
    .th-wrapper {
      cursor: pointer;
      color: var.$dark-3;
    }

    .header-item .th-wrapper {
      @include mixins.font-12px-18lh-Bold-Upper;
      display: flex;
      width: 100%;
      height: 100%;
    }

    .header-item .th-wrapper .arrows-wrapper {
      display: flex;
      flex-direction: column;
      margin-left: 10px;
      justify-content: space-around;
    }

    .header-item .th-wrapper .arrows-wrapper.centralized {
      justify-content: center;
    }

    @for $column from 0 through 11 {
      .th-wrapper.header-column-#{$column} {
        width: max-content;
        margin-right: 36px;
      }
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
  }
}
</style>
