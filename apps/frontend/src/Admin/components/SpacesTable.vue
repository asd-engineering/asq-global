<template>
  <div v-if="spaces" class="spaces-table">
    <div class="table-title">
      {{ $tc('admin.records_shown', spaces.length) }}
    </div>
    <DataTable
      v-if="dataTable"
      :header-fields="tableLabels"
      :sort-field="tableSettings.sortField"
      :sort="tableSettings.sort"
      :data="dataTable"
      :is-loading="tableSettings.isLoading"
      :css="tableSettings.datatableCSS"
      class="space-table"
      :not-found-msg="$t('profile.history_page.no_history')"
      track-by="cityName"
      @on-update="updateSort"
    >
      <template #spaceNameSlot="props">
        <span>
          {{ props.rowData.spaceName }}
        </span>
      </template>
      <template #venueNameSlot="props">
        <span>
          {{ props.rowData.venueName }}
        </span>
      </template>
      <template #organisationNameSlot="props">
        <span>
          {{ props.rowData.organisationName }}
        </span>
      </template>
      <template #actionSlot="props">
        <WMButton
          small
          icon-class-name="fa-solid fa-eye fa-sm"
          @click="$emit('go-to-vendor', props.rowData.organisationName)"
        >
          <span style="margin-left: 5px">{{
            $t('admin.space.check_vendor')
          }}</span>
        </WMButton>
      </template>
    </DataTable>
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  ref,
  watch,
  ComputedRef,
  SetupContext
} from '@vue/composition-api';
import { orderBy } from 'lodash';
import DataTable from '@/components/DataTable.vue';
import {
  GetAllSpacesQuery,
  GetAllSpacesQueryVariables,
  useGetAllSpacesQuery,
  Space
} from '@/generated-types/graphql.types';
import { SPACE_DATA_TABLE_SETTINGS } from '@/Admin/const';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import i18n from '@/i18n/i18n-setup';
import { Translation } from '@/typings/general';

const tableLabels: {
  name: string;
  label: Translation;
  sortable: boolean;
  customElement: string;
}[] = [
  {
    name: 'spaceName',
    label: i18n.t('admin.space.space_name'),
    sortable: true,
    customElement: 'spaceNameSlot'
  },
  {
    name: 'venueName',
    label: i18n.t('admin.space.venue_name'),
    sortable: true,
    customElement: 'venueNameSlot'
  },
  {
    name: 'organisationName',
    label: i18n.t('admin.space.organisation_name'),
    sortable: true,
    customElement: 'organisationNameSlot'
  },
  {
    name: 'action',
    label: i18n.t('admin.action'),
    sortable: false,
    customElement: 'actionSlot'
  }
];

type DataTableType = {
  spaceName: string;
  venueName: string;
  organisationName: string;
};

type ActiveSpace = {
  __typename?: "Space";
  space_id: number;
  internal_name: string;
  organisation_name: string;
  venue: { __typename?: "Venue"; venue_name: string }
}

export default defineComponent({
  components: {
    DataTable
  },
  setup(props: unknown, context: SetupContext) {
    const { emit } = context;
    const dataTable = ref<DataTableType[]>([]);

    const { result }: UseQueryReturn<
      GetAllSpacesQuery,
      GetAllSpacesQueryVariables
    > = useGetAllSpacesQuery();
    const spaces: ComputedRef<Array<ActiveSpace>> = computed(
      () => result?.value?.get_all_spaces || []
    );

    watch(
      () => spaces.value,
      () => {
        if (spaces.value) {
          dataTable.value = spaces.value.map((space: ActiveSpace) => ({
            spaceName: space.internal_name,
            venueName: space.venue.venue_name,
            organisationName: space.organisation_name,
          })).sort((a, b) => a.spaceName.localeCompare(b.spaceName));
        }
      },
      { immediate: true }
    );

    const updateSort = ({ sortField, sort }): void => {
      dataTable.value = orderBy(dataTable.value, [sortField], [sort]);
    };

    return {
      dataTable,
      spaces,
      tableLabels,
      tableSettings: computed(() => SPACE_DATA_TABLE_SETTINGS),
      updateSort
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.space-table {
  margin-top: 30px;
}
.modal__wrapper ::v-deep {
  .modal__popup {
    padding: 47px 0 0 !important;
  }
}
::v-deep .space-table {
  width: 100%;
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

  .activation-icon {
    color: var.$green-1;
  }

  .deactivation-icon {
    color: var.$red-1;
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
