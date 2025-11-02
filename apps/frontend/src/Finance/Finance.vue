<template>
  <main class="finance">
    Finance
    <DataTable
      :header-fields="fields"
      :data="data || []"
      :css="css"
      class="history-table"
      :not-found-msg="$t('profile.history_page.no_history')"
    >
    </DataTable>
  </main>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import DataTable from '@/components/DataTable.vue';

const fields = [
  {
    name: 'created',
    label: 'CREATED',
    sortable: true
  },
  {
    name: 'invoice',
    label: 'INVOICE #',
    sortable: true
  },
  {
    name: 'host',
    label: 'HOST',
    sortable: true
  },
  {
    name: 'invoiced',
    label: 'INVOICED',
    sortable: true
  },
  {
    name: 'paid',
    label: 'PAID',
    sortable: true
  }
];

const css = {
  table: 'table table-hover table-center',
  theadTh: 'header-item',
  thWrapper: 'th-wrapper',
  arrowsWrapper: 'arrows-wrapper',
  arrowUp: 'arrow up',
  arrowDown: 'arrow down',
  footer: 'footer'
};

export default defineComponent({
  components: {
    DataTable
  },
  setup() {
    const data = [];
    return {
      fields,
      data,
      css
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.finance {
  width: 100%;
  ::v-deep .history-table {
    width: 100%;
    .status-slot {
      @include mixins.font-12px-18lh-Bold-Upper;
      width: 107px;
      text-align: center;
      border-radius: 4px;
      padding: 5px 9px;
      &.status-transferred {
        background-color: var.$green-3;
      }
      &.status-review {
        background-color: var.$blue-4;
      }
      &.status-pending {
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
  }
}
</style>
