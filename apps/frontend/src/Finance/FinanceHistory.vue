<template>
  <main class="finance-history">
    <FinanceTable :loading="loading" :value="data" :columns="columns" />
  </main>
</template>
<script lang="ts">
import FinanceTable from '@/Finance/components/FinanceTable.vue';
import { defineComponent, computed } from '@vue/composition-api';
import { useFinanceHistoryQuery } from '@/generated-types/graphql.types';
import i18n from '@/i18n/i18n-setup';

export default defineComponent({
  components: {
    FinanceTable
  },
  setup() {
    const { result, loading } = useFinanceHistoryQuery();
    const allUserFinanceHistory = computed(() => {
      const history = result?.value?.all_finance_history;

      return history?.map(item => {
        return {
          status: item?.payout_status,
          booking_id: item?.booking_id,
          invoice_id: item?.invoice_id,
          payout_amount: item?.payout_amount,
          ts_created: item?.ts_created,
          document: item?.invoice_type
        };
      });
    });

    const columns = computed(() => {
      return [
        {
          name: 'ts_created',
          label: i18n.t('finance.history.table.columns.created'),
          sortable: true,
          customElement: 'date'
        },
        {
          name: 'document',
          label: i18n.t('finance.history.table.columns.document'),
          sortable: true,
          customElement: 'document'
        },
        {
          name: 'invoice_id',
          label: i18n.t('finance.history.table.columns.invoice'),
          sortable: true
        },
        {
          name: 'booking_id',
          label: i18n.t('finance.history.table.columns.booking'),
          sortable: true,
          customElement: 'booking'
        },
        {
          name: 'payout_amount',
          label: i18n.t('finance.history.table.columns.amount'),
          sortable: true,
          customElement: 'amount'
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

    return {
      columns,
      data: allUserFinanceHistory,
      loading
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.finance-history {
  &-type {
    width: 40%;
  }
  &-time-select {
    width: 160px;
  }
  ::v-deep &-table {
    width: 100%;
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
        padding: 15px 0;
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
  & > * {
    margin-top: 12px;
  }
  &-info {
    @include mixins.font-14px-20lh-Regular;
    display: block;
    margin: 24px 0 18px 0;
    color: var.$blue-1;
  }

  @media #{var.$large} {
    &.column {
      width: 100% !important;
    }
  }
  @media #{var.$medium} {
    &.column {
      width: 100% !important;
    }
  }
}
</style>
