<template>
  <div class="admin-dashboard">
    <div class="tabs">
      <div v-for="(tab, key) in TABS" :key="key">
        <WMButton
          small
          :color="selectedTab === tab.name ? 'primary' : 'accent'"
          class="tab"
          :class="{ 'tab--selected': selectedTab === tab.name }"
          :icon-class-name="tab.iconClass"
          @click="onTabClick(tab.name)"
        >
          <span style="margin-left: 5px">{{ tab.title }}</span>
        </WMButton>
      </div>
    </div>
    <CitiesTable v-if="selectedTab === 'cities'" />
    <FeedbacksTable v-if="selectedTab === 'feedbacks'" />
    <HighlightedDashboard v-if="selectedTab === 'highlighted'" />
    <VendorsTable v-if="selectedTab === 'vendors'" />
    <BookersTable v-if="selectedTab === 'bookers'" />
    <BookingsPayout v-if="selectedTab === 'payouts'" />
    <SpacesTable v-if="selectedTab === 'spaces'" @go-to-vendor="goToVendor" />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  ComputedRef,
  SetupContext
} from '@vue/composition-api';
import CitiesTable from '@/Admin/components/CitiesTable.vue';
import VendorsTable from '@/Admin/components/VendorsTable.vue';
import BookersTable from '@/Admin/components/BookersTable.vue';
import HighlightedDashboard from '@/Admin/components/HighlightedDashboard.vue';
import FeedbacksTable from '@/Admin/components/FeedbacksTable.vue';
import BookingsPayout from '@/Admin/components/BookingsPayout.vue';
import SpacesTable from '@/Admin/components/SpacesTable.vue';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { AdminRoutes } from '@/Admin/admin.const';

export default defineComponent({
  components: {
    BookersTable,
    CitiesTable,
    FeedbacksTable,
    HighlightedDashboard,
    BookingsPayout,
    SpacesTable,
    VendorsTable
  },
  setup(props: unknown, context: SetupContext) {
    const { root } = context;
    const TABS: { name: string; title: string; iconClass: string }[] = [
      {
        name: 'vendors',
        title: root.$i18n.t('admin.vendor.tab_name').toString(),
        iconClass: 'fa-solid fa-house fa-sm'
      },
      {
        name: 'bookers',
        title: root.$i18n.t('admin.booker.tab_name').toString(),
        iconClass: 'fa-sharp fa-solid fa-magnifying-glass-location fa-sm'
      },
      {
        name: 'cities',
        title: root.$i18n.t('admin.city.tab_name').toString(),
        iconClass: 'fa-solid fa-city fa-sm'
      },
      {
        name: 'feedbacks',
        title: root.$i18n.t('admin.feedback.tab_name').toString(),
        iconClass: 'fa-solid fa-star fa-sm'
      },
      {
        name: 'highlighted',
        title: root.$i18n.t('admin.highlighted.tab_name').toString(),
        iconClass: 'fa-solid fa-fire-flame-curved fa-sm'
      },
      {
        name: 'payouts',
        title: root.$i18n.t('admin.payouts.tab_name').toString(),
        iconClass: 'fa-solid fa-receipt fa-sm'
      },
      {
        name: 'spaces',
        title: root.$i18n.t('admin.space.tab_name').toString(),
        iconClass: 'fa-solid fa-handshake fa-sm'
      }
    ];
    const urlTab: ComputedRef<string> = computed(() => root.$route.params.tab);
    const selectedTab: ComputedRef<string> = computed(
      () => urlTab.value || TABS[0].name
    );

    const onTabClick = (tabName: string): void => {
      globalThis.$router.push(
        useGetLocalizedPath(`${AdminRoutes.ADMIN}/${tabName}`)
      );
    };

    const goToVendor = (organisationName: string): void => {
      onTabClick('vendors');
      setTimeout(() => {
        const tableRow = document.getElementById(organisationName);
        if (!tableRow) return;

        root.$scrollTo(tableRow, 500, { offset: -100 });
        const row = tableRow?.closest('tr');
        if (!row) return;

        row.classList.add('highlighted-row');
      }, 500);
    }

    return {
      selectedTab,
      TABS,
      goToVendor,
      onTabClick
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.admin-dashboard {
  padding: 0 20px;

  .tabs {
    display: flex;
    flex-direction: row;
    align-items: center;
    justify-content: flex-start;
    border-bottom: var.$border-1-gray;
    height: 50px;
    overflow-x: auto;
    overflow-y: hidden;

    .tab {
      margin-right: 10px;
    }
  }

  ::v-deep .highlighted-row {
    background-color: var.$blue-3;
    transition: background-color 0.5s;
  }
}
</style>
