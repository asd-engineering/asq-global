<template>
  <main class="coupons-management">
    <section class="coupons-management-header">
      <div class="back-btn-wrapper">
        <BackButton
          :fallback="
            useGetLocalizedPath(
              `${BookingRoutes.BOOKINGS}/${BookingRoutes.VENDOR}/${venueId}`
            )
          "
        />
      </div>
      <WMButton
        icon-class-name="fa-solid fa-circle-plus fa-lg"
        @click="createCouponModalStatus = true"
      >
        <span style="margin-left: 5px">{{
          $t('coupon.add_new_coupon_button')
        }}</span>
      </WMButton>
    </section>
    <section v-if="dataTable" class="coupons-management-table">
      <article v-for="(_, spaceName) in dataTable" :key="spaceName">
        <div class="coupons-management-table-header">
          {{
            spaceName === '0'
              ? $t('coupon.coupon_table_names.for_all_spaces')
              : $t('coupon.coupon_table_names.for_space', { name: spaceName })
          }}
        </div>
        <div class="coupons-management-table-wrapper">
          <DataTable
            :header-fields="tableLabels"
            :sort-field="tableSettings.sortField"
            :sort="tableSettings.sort"
            :data="dataTable[spaceName]"
            :is-loading="tableSettings.isLoading"
            :css="tableSettings.datatableCSS"
            class="coupons-table"
            :not-found-msg="$t('profile.history_page.no_history')"
            track-by="couponCode"
            @on-update="params => updateSort(params, spaceName)"
          >
            <template #couponCodeSlot="props">
              <span>
                {{ props.rowData.couponCode }}
              </span>
            </template>
            <template #descriptionSlot="props">
              <span>
                {{ props.rowData.description || '-' }}
              </span>
            </template>
            <template #startsFromSlot="props">
              <span>
                {{ props.rowData.startsFrom }}
              </span>
            </template>
            <template #expiresAtSlot="props">
              <span>
                {{ props.rowData.expiresAt ? props.rowData.expiresAt : '-' }}
              </span>
            </template>
            <template #discountSlot="props">
              <span> {{ props.rowData.discount }}% </span>
            </template>
            <template #usageLimitSlot="props">
              <span>
                {{ props.rowData.usageLimit }}
              </span>
            </template>
            <template #timesAppliedSlot="props">
              <span>
                {{ props.rowData.timesApplied }}
              </span>
            </template>
            <template #timesUsedSlot="props">
              <span>
                {{ props.rowData.timesUsed }}
              </span>
            </template>
            <template #isActiveSlot="props">
              <span>
                <i
                  :class="`${
                    props.rowData.isActive
                      ? 'activation-icon fa-solid fa-circle-check'
                      : 'deactivation-icon fa-circle-xmark'
                  } fa-solid fa-sm`"
                />
              </span>
            </template>
            <template #createdSlot="props">
              <span>
                {{ props.rowData.created }}
              </span>
            </template>
            <template #actionSlot="props">
              <WMButton
                small
                danger
                :disabled="!props.rowData.isActive"
                icon-class-name="fa-solid fa-right-to-bracket fa-sm"
                @click="deleteCouponId = props.rowData.couponId"
              >
                <span style="margin-left: 5px">{{
                  $t('coupon.button_delete')
                }}</span>
              </WMButton>
              <WMButton
                small
                color="accent"
                icon-class-name="fa-solid fa-right-to-bracket fa-sm"
                @click="handleUpdateCoupon(props.rowData.couponId, spaceName)"
              >
                <span style="margin-left: 5px">Update</span>
              </WMButton>
            </template>
          </DataTable>
        </div>
      </article>
    </section>
    <CreateCouponModal
      v-if="createCouponModalStatus"
      v-scroll-lock="createCouponModalStatus"
      :venue-id="venueId"
      :coupon-data="coupon"
      @close="handleCloseCouponModal"
      @onSubmit="handleSubmitCouponModal"
    />
    <DeleteCouponModal
      v-if="deleteCouponId"
      v-scroll-lock="deleteCouponId"
      :coupon-id="deleteCouponId"
      @close="deleteCouponId = null"
      @onDelete="refetchCoupons"
    />
  </main>
</template>

<script lang="ts">
import BackButton from '@/components/BackButton.vue';
import {
  computed,
  defineComponent,
  ref,
  watch,
  onBeforeMount,
  SetupContext
} from '@vue/composition-api';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { useGetAllVenueCouponsQuery } from '@/generated-types/graphql.types';
import CreateCouponModal from '@/Coupon/components/CreateCouponModal.vue';
import DataTable from '@/components/DataTable.vue';
import { orderBy } from 'lodash';
import { COUPON_DATA_TABLE_SETTINGS } from '@/Admin/const';
import i18n from '@/i18n/i18n-setup';
import DeleteCouponModal from '@/Coupon/components/DeleteCouponModal.vue';
import { dateDSTCheck } from '@/util/dates';
import { BookingRoutes } from '@/Booking/booking.const';

const tableLabels = [
  {
    name: 'couponCode',
    label: i18n.t('coupon.table_column_names.coupon_code'),
    sortable: true,
    customElement: 'couponCodeSlot'
  },
  {
    name: 'description',
    label: i18n.t('coupon.table_column_names.description'),
    sortable: true,
    customElement: 'descriptionSlot'
  },
  {
    name: 'startsFrom',
    label: i18n.t('coupon.table_column_names.valid_from'),
    sortable: true,
    customElement: 'startsFromSlot'
  },
  {
    name: 'expiresAt',
    label: i18n.t('coupon.table_column_names.valid_until'),
    sortable: true,
    customElement: 'expiresAtSlot'
  },
  {
    name: 'discount',
    label: i18n.t('coupon.table_column_names.discount'),
    sortable: true,
    customElement: 'discountSlot'
  },
  {
    name: 'usageLimit',
    label: i18n.t('coupon.table_column_names.usage_limit'),
    sortable: true,
    customElement: 'usageLimitSlot'
  },
  {
    name: 'timesApplied',
    label: i18n.t('coupon.table_column_names.times_applied'),
    sortable: true,
    customElement: 'timesAppliedSlot'
  },
  {
    name: 'timesUsed',
    label: i18n.t('coupon.table_column_names.times_used'),
    sortable: true,
    customElement: 'timesUsedSlot'
  },
  {
    name: 'isActive',
    label: i18n.t('coupon.table_column_names.active'),
    sortable: true,
    customElement: 'isActiveSlot'
  },
  {
    name: 'created',
    label: i18n.t('coupon.table_column_names.created_at'),
    sortable: true,
    customElement: 'createdSlot'
  },
  {
    name: 'action',
    label: i18n.t('coupon.table_column_names.action'),
    sortable: false,
    customElement: 'actionSlot'
  }
];

export default defineComponent({
  name: 'CouponManagement',
  components: {
    DeleteCouponModal,
    DataTable,
    BackButton,
    CreateCouponModal
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const venueId = +root.$route.params.venueId;
    const createCouponModalStatus = ref<boolean>(false);
    const deleteCouponId = ref<boolean>(null);
    const dataTable = ref<any>(null);

    const { result, refetch } = useGetAllVenueCouponsQuery({ venueId });

    const coupons = computed(() => result?.value?.get_all_venue_coupons);
    const coupon = ref<object>(null);

    watch(
      () => coupons.value,
      () => {
        if (coupons.value) {
          dataTable.value = coupons.value?.reduce(
            (acc, coupon) => {
              const data = {
                couponId: coupon?.coupon_id,
                couponCode: coupon?.coupon_code,
                description: coupon?.coupon_description,
                startsFrom: dateDSTCheck(
                  coupon?.starts_from,
                  globalThis.$timezone,
                  'YYYY-MM-DD HH:mm'
                ),
                expiresAt: coupon?.expires_at
                  ? dateDSTCheck(
                      coupon?.expires_at,
                      globalThis.$timezone,
                      'YYYY-MM-DD HH:mm'
                    )
                  : null,
                discount: coupon?.discount_percentage,
                spaceId: coupon?.space ? coupon?.space.space_id : null,
                usageLimit: coupon?.usage_limit,
                timesApplied: coupon?.times_applied,
                timesUsed: coupon?.times_used,
                isActive: coupon?.is_active,
                created: dateDSTCheck(
                  coupon?.ts_created,
                  globalThis.$timezone,
                  'YYYY-MM-DD HH:mm'
                ),
                isMultiUse: coupon?.is_multi_use
              };
              if (!coupon.space) {
                acc[0].push(data);
              } else if (
                !Object.prototype.hasOwnProperty.call(
                  acc,
                  coupon.space.internal_name
                )
              ) {
                acc[coupon.space.internal_name] = [data];
              } else {
                acc[coupon.space.internal_name].push(data);
              }

              return acc;
            },
            { 0: [] }
          );
        }
      },
      { immediate: true }
    );

    const handleUpdateCoupon = (couponId, spaceName) => {
      coupon.value = dataTable.value[spaceName].find(
        coupon => coupon.couponId === couponId
      );
      createCouponModalStatus.value = true;
    };

    const handleCloseCouponModal = () => {
      createCouponModalStatus.value = false;
      coupon.value = null;
    };

    const handleSubmitCouponModal = () => {
      refetch();
      handleCloseCouponModal();
    };

    const updateSort = ({ sortField, sort }, spaceName): void => {
      dataTable.value[spaceName] = orderBy(
        dataTable.value[spaceName],
        [sortField],
        [sort]
      );
    };

    const refetchCoupons = () => {
      refetch();
    };

    onBeforeMount(() => {
      if (globalThis.$i18n.locale === 'nl') {
        import('vue2-datepicker/locale/nl');
      }
    });

    return {
      createCouponModalStatus,
      coupon,
      dataTable,
      deleteCouponId,
      tableLabels,
      tableSettings: computed(() => COUPON_DATA_TABLE_SETTINGS),
      venueId,
      BookingRoutes,
      handleCloseCouponModal,
      handleSubmitCouponModal,
      handleUpdateCoupon,
      refetchCoupons,
      updateSort,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.coupons-management {
  &-header {
    @include mixins.flex-center-start;
    margin-bottom: 24px;
    .rounded-button {
      margin: 0 20px 0 0;
    }
    .primary {
      height: 44px;
    }
    @media #{var.$small-s} {
      @include mixins.flex-column-start;
      .rounded-button {
        margin-bottom: 16px;
      }
    }
  }
  article {
    margin-bottom: 20px;
  }
  &-table {
    display: block;
    width: 100%;
    margin: 0 auto;
    &-header {
      margin-bottom: 30px;
      @include mixins.font-18px-24lh-Medium;
      text-align: center;
    }
    &-wrapper {
      overflow: scroll;
      padding-bottom: 12px;
    }
  }
}
.coupons-table::v-deep {
  width: 1600px;
  overflow: auto;

  thead {
    cursor: pointer;
    background-color: rgba(var.$blue-4, 0.6);
  }

  thead tr th {
    font-weight: bold;
    padding: 12px 30px 12px 42px;
    border: var.$border-1-blue-3;
  }

  td.column-0 {
    max-width: 220px;
    min-width: 220px;
    span {
      word-break: break-word;
    }
  }
  td.column-1 {
    max-width: 160px;
    min-width: 160px;
    span {
      display: block;
      max-height: 80px;
      overflow-y: auto;
      word-break: break-word;
      padding: 0 9px 0 4px;
    }
  }
  td.column-2 {
    width: 152px;
  }
  td.column-3 {
    width: 152px;
  }
  th.header-item {
    padding: 12px 22px 12px 28px;
  }

  tbody tr td {
    text-align: center;
    padding: 8px;
    border: var.$border-1-blue-4;
  }
  .header-item .th-wrapper {
    @include mixins.font-12px-18lh-Bold-Upper;
    display: flex;
    justify-content: center;
    width: 100%;
    height: 100%;
    white-space: nowrap;
  }

  .ui-button {
    width: 120px;
    &:first-child {
      margin-bottom: 8px;
    }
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
    border-bottom: var.$border-3-dark-3;
  }

  .arrow.down {
    border-top: var.$border-3-dark-3;
  }

  .activation-icon {
    color: var.$green-1;
  }

  .deactivation-icon {
    color: var.$red-1;
  }
}
</style>
