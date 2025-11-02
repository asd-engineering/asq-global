<template>
  <div class="services-table">
    <DataTable
      v-if="tableData && tableData.length > 0"
      :header-fields="tableLabels"
      :sort-field="tableSettings.sortField"
      :sort="tableSettings.sort"
      :data="tableData"
      :is-loading="tableSettings.isLoading"
      :css="tableSettings.datatableCSS"
      class="history-table"
      :not-found-msg="$t('profile.history_page.no_history')"
      track-by="status"
      @on-update="updateSort"
    >
      <div
        slot="statusSlot"
        slot-scope="props"
        :class="`status-slot status-${props.rowData.status}`"
        @click="serviceClicked(props.rowData)"
      >
        <i
          :class="`fa-solid fa-${
            props.rowData.status === 'available' ? 'check' : 'xmark'
          } fa-xs`"
        />
        <span style="margin-left: 5px">
          {{
            $t(`services.button_label_${props.rowData.status.toLowerCase()}`)
          }}
        </span>
      </div>
      <div
        slot="isMandatorySlot"
        slot-scope="props"
        class="is-mandatory-slot"
        @click="serviceClicked(props.rowData)"
      >
        <i
          :class="`fa-solid fa-${
            props.rowData.is_mandatory ? 'check' : 'xmark'
          } fa-xs`"
        />
      </div>
      <div
        slot="spaceCountSlot"
        slot-scope="props"
        :class="['space-count-slot', props.rowData.status]"
        @click="serviceClicked(props.rowData)"
      >
        <span>
          {{ props.rowData.spaces_count }}
        </span>
      </div>
      <div
        slot="inventorySlot"
        slot-scope="props"
        :class="['inventory-slot', props.rowData.status]"
        @click="serviceClicked(props.rowData)"
      >
        <span>{{ props.rowData.max_inventory || '-' }}</span>
      </div>
      <div
        slot="priceSlot"
        slot-scope="props"
        :class="['price-slot', props.rowData.status]"
        @click="serviceClicked(props.rowData)"
      >
        <span v-if="props.rowData.price === null">-</span>
        <span v-else>
          {{ props.rowData.price | currency }}
          <span v-if="props.rowData.price">
            {{
              $t(
                `inventory_management.modal.order_type.${props.rowData.venue_service_order_type.toLowerCase()}.price_label`
              )
            }}
          </span>
        </span>
      </div>
      <div
        slot="nameSlot"
        slot-scope="props"
        class="name-slot"
        @click="serviceClicked(props.rowData)"
      >
        <i
          :class="[
            props.rowData.status,
            `fa-solid fa-${$t(
              `filter.facility.${props.rowData.system_service_name}.icon`
            )} fa-xs`
          ]"
        />
        <div class="name-slot__title">
          <span :class="props.rowData.status">{{
            $t(`filter.facility.${props.rowData.system_service_name}.title`)
          }}</span>
          <QuestionPopover
            v-if="
              $te(
                `filter.facility.${props.rowData.system_service_name}.description`
              )
            "
            :description="
              $t(
                `filter.facility.${props.rowData.system_service_name}.description`
              )
            "
          />
        </div>
      </div>
    </DataTable>
    <WMModal v-model="showModal">
      <ManageInventory
        v-model="selectedService"
        :venue-id="venueId"
        @submit="
          showModal = false;
          refetchServices();
        "
      />
    </WMModal>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed, ref, watch } from '@vue/composition-api';
import { orderBy } from 'lodash';
import QuestionPopover from '@/uikit/QuestionPopover.vue';
import ManageInventory from '@/Services/components/ManageInventory.vue';
import {
  useGetServicesByVenueIdQuery,
  GetServicesByVenueIdQuery,
  GetServicesByVenueIdQueryVariables,
  InventoryService
} from '@/generated-types/graphql.types';
import DataTable from '@/components/DataTable.vue';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { IServiceTableRow, TableLabel } from '@/Services/services.types';
import { DATA_TABLE_SETTINGS } from '@/Services/services.const';
import i18n from '@/i18n/i18n-setup';

const tableLabels: TableLabel[] = [
  {
    name: 'system_service_name',
    label: i18n.t('services.table.labels.name'),
    sortable: true,
    customElement: 'nameSlot'
  },
  {
    name: 'max_inventory',
    label: i18n.t('services.table.labels.inventory'),
    sortable: true,
    customElement: 'inventorySlot'
  },
  {
    name: 'price',
    label: i18n.t('services.table.labels.price'),
    sortable: true,
    customElement: 'priceSlot'
  },
  {
    name: 'spaces_count',
    label: i18n.t('services.table.labels.space'),
    sortable: true,
    customElement: 'spaceCountSlot'
  },
  {
    name: 'is_mandatory',
    label: i18n.t('services.table.labels.mandatory'),
    sortable: true,
    customElement: 'isMandatorySlot'
  },
  {
    name: 'status',
    label: i18n.t('services.table.labels.status'),
    sortable: true,
    customElement: 'statusSlot'
  }
];

export default defineComponent({
  components: {
    DataTable,
    ManageInventory,
    QuestionPopover
  },
  props: {
    venueId: {
      type: Number,
      default: 0
    }
  },
  setup(props: any) {
    const showModal = ref<boolean>(false);
    const selectedService = ref<any>(null);
    const tableData = ref<IServiceTableRow[]>([]);

    const {
      result,
      refetch: refetchServices
    }: UseQueryReturn<
      GetServicesByVenueIdQuery,
      GetServicesByVenueIdQueryVariables
    > = useGetServicesByVenueIdQuery({
      venue_id: props.venueId
    });

    const services = computed<InventoryService[]>(
      () => result?.value?.inventory_services.filter(Boolean) || []
    );

    watch(
      () => props.venueId,
      () => {
        if (props.venueId) {
          refetchServices({ venue_id: props.venueId });
        }
      },
      { immediate: true }
    );

    watch(
      () => services.value,
      () => {
        if (services.value) {
          tableData.value = services.value.map((service: InventoryService) => ({
            venue_id: props.venueId,
            service_id: service.venue_service_id,
            spaces_count: service.related_spaces.length,
            status: service.is_enabled ? 'available' : 'disabled',
            ...service
          }));
        }
      },
      { immediate: true }
    );

    const updateSort = ({ sortField, sort }): void => {
      tableData.value = orderBy(tableData.value, [sortField], [sort]);
    };

    const serviceClicked = (service: IServiceTableRow): void => {
      selectedService.value = service;
      showModal.value = true;
    };

    return {
      selectedService,
      showModal,
      tableData,
      tableLabels,
      tableSettings: computed(() => DATA_TABLE_SETTINGS),
      refetchServices,
      serviceClicked,
      updateSort
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.services-table {
  margin-top: 30px;
}
.modal__wrapper ::v-deep {
  overflow: hidden;
  .modal__popup {
    padding: 17px 0 0 !important;
  }
}
::v-deep .history-table {
  width: 100%;

  @media #{var.$small} {
    display: inline-block;
    overflow: scroll;
  }

  .th-wrapper {
    white-space: nowrap;
  }

  .status-slot {
    @include mixins.font-12px-18lh-Bold-Upper;
    width: 107px;
    text-align: center;
    border-radius: 4px;
    padding: 5px 9px;
    &.status-available {
      background-color: var.$green-3;
    }
    &.status-disabled {
      background-color: var.$dark-4;
    }

    .fa-xmark {
      color: var.$red-1;
    }
  }
  .is-mandatory-slot {
    margin-left: 30px;
    .fa-xmark {
      color: var.$red-1;
    }
    .fa-check {
      color: var.$green-4;
    }
  }
  .disabled {
    opacity: 0.4;
  }
  .name-slot {
    cursor: pointer;
    display: flex;
    align-items: center;

    i {
      display: flex;
      align-items: center;
      margin-right: 5px;
      width: 20px;
      height: 20px;

      &::before {
        font-size: 15px;
      }
    }

    &__title {
      display: flex;
    }
  }
  .space-count-slot {
    width: 24px;
    height: 24px;
    border: var.$border-1-gray;
    border-radius: 50%;
    margin-left: 6px;
    @include mixins.font-12px-16lh-Regular;
    @include mixins.flex-center;
  }
  tbody {
    @include mixins.font-14px-20lh-Regular;
    tr {
      border-bottom: var.$border-1-dark-4;
    }
    tr td {
      padding: 15px 5px;

      @media #{var.$small} {
        .name-slot {
          min-width: 150px;
        }

        .inventory-slot {
          text-align: center;
        }
      }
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
    margin-right: 15px;

    @media #{var.$small} {
      justify-content: center;
    }
  }

  .header-item .th-wrapper .arrows-wrapper {
    display: flex;
    flex-direction: column;
    margin-left: 10px;
    justify-content: space-around;

    @media #{var.$small} {
      margin-left: 5px;
    }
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
</style>
