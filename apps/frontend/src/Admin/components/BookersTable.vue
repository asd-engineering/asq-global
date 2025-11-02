<template>
  <div v-if="bookers" class="bookers-table">
    <div class="table-title">
      {{ $tc('admin.records_shown', bookers.length) }}
    </div>
    <DataTable
      v-if="dataTable"
      :header-fields="tableLabels"
      :sort-field="tableSettings.sortField"
      :sort="tableSettings.sort"
      :data="dataTable"
      :is-loading="tableSettings.isLoading"
      :css="tableSettings.datatableCSS"
      class="booker-table"
      :not-found-msg="$t('profile.history_page.no_history')"
      track-by="firstName"
      @on-update="updateSort"
    >
      <template #firstNameSlot="props">
        <span>
          {{ props.rowData.firstName }}
        </span>
      </template>
      <template #lastNameSlot="props">
        <span>
          {{ props.rowData.lastName }}
        </span>
      </template>
      <template #phoneSlot="props">
        <span>
          {{ props.rowData.phone }}
        </span>
      </template>
      <template #emailSlot="props">
        <span>
          {{ props.rowData.email }}
        </span>
      </template>
      <template #actionSlot="props">
        <WMButton
          small
          icon-class-name="fa-solid fa-right-to-bracket fa-sm"
          @click="loginAsBooker(props.rowData)"
        >
          <span style="margin-left: 5px">{{
            $t('login.button_label_login')
          }}</span>
        </WMButton>
      </template>
    </DataTable>
    <BookerAuthorizator
      v-if="selectedBookerId"
      :id="selectedBookerId"
      @authorized="selectedBookerAuthorized"
    />
  </div>
</template>

<script lang="ts">
import i18n from '@/i18n/i18n-setup';
import {
  defineComponent,
  ref,
  computed,
  watch
} from '@vue/composition-api';
import { orderBy } from 'lodash';
import DataTable from '@/components/DataTable.vue';
import { useGetCustomersQuery } from '@/generated-types/graphql.types';
import { DATA_TABLE_SETTINGS } from '@/Admin/const';
import BookerAuthorizator from '@/Admin/components/BookerAuthorizator.vue';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { BookingRoutes } from '@/Booking/booking.const';
import { Nullable, Undefined } from '@/typings/global';
import { Translation } from '@/typings/general';

const tableLabels: {
  name: string;
  label: Translation;
  sortable: boolean;
  customElement: string;
}[] = [
  {
    name: 'firstName',
    label: i18n.t('profile.account_page.first_name'),
    sortable: true,
    customElement: 'firstNameSlot'
  },
  {
    name: 'lastName',
    label: i18n.t('profile.account_page.last_name'),
    sortable: true,
    customElement: 'lastNameSlot'
  },
  {
    name: 'phone',
    label: i18n.t('profile.account_page.phone'),
    sortable: true,
    customElement: 'phoneSlot'
  },
  {
    name: 'email',
    label: i18n.t('profile.account_page.email_address'),
    sortable: true,
    customElement: 'emailSlot'
  },
  {
    name: 'action',
    label: i18n.t('admin.action'),
    sortable: false,
    customElement: 'actionSlot'
  }
];

type DataTableType = {
  accountId: Undefined<number>;
  firstName: Undefined<string>;
  lastName: Undefined<string>;
  phone: Undefined<string>;
  email: Undefined<string>;
};

export default defineComponent({
  components: {
    BookerAuthorizator,
    DataTable
  },
  setup() {
    const dataTable = ref<Nullable<DataTableType>>(null);

    const { result } = useGetCustomersQuery();
    const bookers = computed(
      () => result?.value?.get_customers
    );

    const selectedBookerId = ref<Nullable<number>>(null);

    watch(
      () => bookers.value,
      () => {
        if (bookers.value) {
          dataTable.value = bookers.value?.map(vendor => ({
            accountId: vendor?.account_id,
            firstName: vendor?.first_name,
            lastName: vendor?.last_name,
            phone: vendor?.phone,
            email: vendor?.email
          }));
        }
      },
      { immediate: true }
    );

    const updateSort = ({ sortField, sort }): void => {
      dataTable.value = orderBy(dataTable.value, [sortField], [sort]);
    };

    const loginAsBooker = (booker: DataTableType): void => {
      selectedBookerId.value = booker.accountId;
    };

    const selectedBookerAuthorized = (): void => {
      globalThis.$router.push(
        useGetLocalizedPath(`${BookingRoutes.BOOKINGS}/${BookingRoutes.ALL}`),
        () => globalThis.$router.go()
      );
    };

    return {
      bookers,
      dataTable,
      selectedBookerId,
      tableLabels,
      tableSettings: computed(() => DATA_TABLE_SETTINGS),
      loginAsBooker,
      selectedBookerAuthorized,
      updateSort
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.modal__wrapper ::v-deep {
  .modal__popup {
    padding: 47px 0 0 !important;
  }
}
::v-deep .booker-table {
  width: 100%;
  margin-top: 30px;

  .disabled {
    color: var.$dark-3;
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
    justify-content: space-around;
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
.table-title {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: center;
  padding: 10px;
}
</style>
