<template>
  <DataTable
    v-if="$mq && !$mq.phone && data"
    :header-fields="columns"
    :sort-field="sortField"
    :sort="sort"
    :data="data"
    :is-loading="loading"
    :css="tableCSS"
    class="finance-table"
    :not-found-msg="notFoundText"
    track-by="created"
    @on-update="onUpdate"
  >
    <div slot="status" slot-scope="props">
      <Label
        v-if="props.rowData.status"
        :color="statusColors[props.rowData.status]"
      >
        {{
          $t(`finance.history.statuses.${props.rowData.status.toLowerCase()}`)
        }}
      </Label>
    </div>
    <div slot="date" slot-scope="props">
      {{ (props.rowData.ts_created || props.rowData.created) | moment('lll') }}
    </div>
    <div slot="document" slot-scope="props">
      {{
        $t(
          `finance.history.document_types.${props.rowData.document.toLowerCase()}`
        )
      }}
    </div>
    <div slot="booking" slot-scope="props">
      <Label type="outline" style="text-align: center">
        ID {{ props.rowData.booking_id }}
      </Label>
    </div>
    <div slot="amount" slot-scope="props">
      {{ props.rowData.payout_amount | currency }}
    </div>
    <div slot="actions" slot-scope="props">
      <ResendInvoiceButton :data="props.rowData" />
    </div>
  </DataTable>
  <ul v-else class="finance-table--mobile">
    <li
      v-for="(item, key) in data"
      :key="key"
      class="finance-table__item--mobile"
    >
      <p class="finance-table__date-item--mobile">
        {{ (item.ts_created || item.created) | moment('lll') }}
      </p>
      <ResendInvoiceButton :data="item" mobile style="margin-right: 8px" />
      <div v-if="host && host.name" class="finance-table__host">
        <p class="finance-table__host-title">{{ host.label }}</p>
        <p class="finance-table__host-name">{{ item[host.name] }}</p>
      </div>
      <ul
        v-if="mobileColumns && mobileColumns.length"
        class="finance-table-items"
      >
        <template v-for="column in mobileColumns">
          <li
            v-if="item[column.name]"
            :key="column.name"
            class="finance-table-items__item"
          >
            <p class="finance-table-items__item-title">
              {{ column.label }}
            </p>
            <p class="finance-table-items__item-data">
              {{
                column.name === 'document'
                  ? $t(
                      `finance.history.document_types.${item[
                        column.name
                      ].toLowerCase()}`
                    )
                  : column.format
                  ? column.format(item[column.name])
                  : item[column.name]
              }}
            </p>
          </li>
        </template>
      </ul>
    </li>
  </ul>
</template>
<script lang="ts">
import { defineComponent, computed, reactive } from '@vue/composition-api';
import { PayoutStatus } from '@/generated-types/graphql.types';
import Label from '@/uikit/Label.vue';
import orderBy from 'lodash/orderBy';
import ResendInvoiceButton from '@/Finance/components/ResendInvoiceButton.vue';
import DataTable from '@/components/DataTable.vue';
import i18n from '@/i18n/i18n-setup';
import { Nullable } from '@/typings/global';

const tableCSS = {
  table: 'table table-hover table-center',
  theadTh: 'header-item',
  thWrapper: 'th-wrapper',
  arrowsWrapper: 'arrows-wrapper',
  arrowUp: 'arrow up',
  arrowDown: 'arrow down',
  footer: 'footer',
  notFoundTd: 'not-found'
};

const statusColors: {
  [P in PayoutStatus]: 'green' | 'blue' | 'yellow' | 'red';
} = {
  [PayoutStatus.Completed]: 'green',
  [PayoutStatus.DuplicatedRequest]: 'blue',
  [PayoutStatus.Pending]: 'yellow',
  [PayoutStatus.Failed]: 'red'
};

const excludedMobileColumns = ['host', 'created', 'ts_created', 'actions'];

export default defineComponent({
  components: {
    DataTable,
    Label,
    ResendInvoiceButton
  },
  props: {
    columns: {
      type: Array as () => Array<{
        name: string;
        label: string;
        sortable: boolean;
        customElement: string;
      }>,
      default: () => []
    },
    value: {
      type: Array as () => Array<any>,
      default: () => []
    },
    loading: {
      type: Boolean,
      default: false
    }
  },
  setup(props) {
    const sortState = reactive<{
      direction: 'desc' | 'asc';
      field: Nullable<string>;
    }>({ direction: 'asc', field: null });

    const data = computed(() => {
      if (sortState.field && sortState.direction) {
        return orderBy(props.value, [sortState.field], [sortState.direction]);
      }
      return props.value;
    });

    const onUpdate = ({ sortField, sort }) => {
      sortState.direction = sort;
      sortState.field = sortField;
    };

    const host = computed(() =>
      props.columns?.find(item => item.name === 'host')
    );

    const mobileColumns = computed(() =>
      props.columns?.filter(item => !excludedMobileColumns.includes(item.name))
    );

    const notFoundText = computed(() =>
      i18n.t('finance.history.table.not_found')
    );

    return {
      data,
      host,
      mobileColumns,
      notFoundText,
      sort: 'asc',
      sortField: 'created',
      statusColors,
      tableCSS,
      onUpdate
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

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
      margin-right: 8px;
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
        margin-right: 0;
        padding: 0 4px;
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
      white-space: nowrap;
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
.resend-invoice-btn {
  margin: 15px 0;
}
</style>
