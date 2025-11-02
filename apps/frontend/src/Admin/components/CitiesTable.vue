<template>
  <div v-if="cities" class="cities-table">
    <div class="table-title">
      {{ $tc('admin.records_shown', cities.length) }}
    </div>
    <DataTable
      v-if="dataTable"
      :header-fields="tableLabels"
      :sort-field="tableSettings.sortField"
      :sort="tableSettings.sort"
      :data="dataTable"
      :is-loading="tableSettings.isLoading"
      :css="tableSettings.datatableCSS"
      class="city-table"
      :not-found-msg="$t('profile.history_page.no_history')"
      track-by="cityName"
      @on-update="updateSort"
    >
      <template #cityNameSlot="props">
        <span>
          {{ props.rowData.cityName }}
        </span>
      </template>
      <template #regionNameSlot="props">
        <span>
          {{ props.rowData.regionName }}
        </span>
      </template>
      <template #cityCounterSlot="props">
        <span>
          {{ props.rowData.cityCounter }}
        </span>
      </template>
      <template #actionSlot="props">
        <WMButton
          small
          icon-class-name="fa-solid fa-eye fa-sm"
          @click="goToCity(props.rowData.cityUrl)"
        >
          <span style="margin-left: 5px">{{
            $t('space.side_actions.button_label_preview')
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
  ComputedRef
} from '@vue/composition-api';
import { orderBy } from 'lodash';
import DataTable from '@/components/DataTable.vue';
import {
  LocationType,
  useGetAllCitiesQuery,
  SeoEntity,
  Maybe
} from '@/generated-types/graphql.types';
import { CITY_DATA_TABLE_SETTINGS } from '@/Admin/const';
import { tableLabels } from '@/Admin/admin.const';
import { DataTableType } from '@/Admin/admin.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { GeoPagesRoutes } from '@/GeoPages/geopages.const';
import { Nullable } from '@/typings/global';

export default defineComponent({
  components: {
    DataTable
  },
  setup() {
    const dataTable = ref<Nullable<DataTableType>>(null);

    const { result } = useGetAllCitiesQuery({
      entityType: LocationType.City,
      showAll: true,
      pagination: {
        page: 1,
        size: 1000
      }
    });
    const cities: ComputedRef<() => Maybe<SeoEntity>[]> = computed(
      () => result?.value?.get_all_locations.result
    );

    watch(
      () => cities.value,
      () => {
        if (cities.value) {
          dataTable.value = cities.value?.map(city => ({
            cityId: city?.seo_entity_id,
            cityName: city?.seo_entity_name,
            cityCounter: city?.counter,
            cityUrl: city?.seo_entity_slug,
            regionName: city?.seo_region_name
          }));
        }
      },
      { immediate: true }
    );

    const updateSort = ({ sortField, sort }): void => {
      dataTable.value = orderBy(dataTable.value, [sortField], [sort]);
    };

    const goToCity = (slug: string): void => {
      let route = globalThis.$router.resolve({
        path: useGetLocalizedPath(`${GeoPagesRoutes.CITIES}${slug}`)
      });
      window.open(route.href, '_blank');
    };

    return {
      cities,
      dataTable,
      tableLabels,
      tableSettings: computed(() => CITY_DATA_TABLE_SETTINGS),
      goToCity,
      updateSort
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.city-table {
  margin-top: 30px;
}
.modal__wrapper ::v-deep {
  .modal__popup {
    padding: 47px 0 0 !important;
  }
}
::v-deep .city-table {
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
