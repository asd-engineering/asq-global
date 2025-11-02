<template>
  <ul class="vendor-sub-link-wrapper">
    <router-link v-for="link in venueLinks" :key="link.title" :to="link.route">
      <ListItem
        class="vendor-sub-link"
        :data-gtm="link.gtmDataName"
        :title="link.title"
        :icon-class="link.icon"
      />
    </router-link>
    <ListItem
      v-if="isOwner && hasActiveSpaces"
      data-gtm="vendor_dashboard_sidebar_calendar_sync_menu_button"
      class="vendor-sub-link"
      :title="$t('booking_calendar.label_google_sync')"
      icon-class="fa-solid fa-calendar-days fa-lg"
      @click="$emit('sync')"
    />
    <router-link
      v-if="isOwner && hasActiveSpaces"
      :to="
        useGetLocalizedPath(
          `${BookingRoutes.BOOKINGS}/${BookingRoutes.VENDOR}/${venueId}${BookingRoutes.COUPONS}`
        )
      "
    >
      <ListItem
        data-gtm="vendor_dashboard_sidebar_manage_discount_coupons_button"
        class="vendor-sub-link"
        :title="$t('coupon.manage_discount_coupons_button')"
        icon-class="fa-solid fa-percent fa-lg"
      />
    </router-link>
    <!-- Disabled until offers are implemented -->
    <ListItem
      v-if="false"
      class="vendor-sub-link"
      :title="$t('booking_calendar.label_create_offer')"
      icon-class="fa-solid fa-circle-plus fa-lg"
      @click="$emit('offer')"
    />
  </ul>
</template>

<script lang="ts">
import i18n from '@/i18n/i18n-setup';
import ListItem from '@/uikit/ListItem.vue';
import { computed, defineComponent } from '@vue/composition-api';
import { BookingRoutes } from '@/Booking/booking.const';
import VueI18n from 'vue-i18n';
import { RoleType } from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';

type LinkType = {
  title: VueI18n.TranslateResult;
  route: string;
  icon: string;
  gtmDataName: string;
};

/** TODO: update according new route logic */
export const links = (hasActiveSpaces: boolean, venueId?: number) =>
  new Array<LinkType>().concat(
    venueId && hasActiveSpaces
      ? {
          title: i18n.t('booking_calendar.label_manage_availability'),
          route: useGetLocalizedPath(
            `${BookingRoutes.BOOKINGS}/${BookingRoutes.VENDOR}/${venueId}/${BookingRoutes.AVAILABILITY}`
          ),
          icon: 'fa-solid fa-lock-open fa-lg',
          gtmDataName: 'vendor_dashboard_sidebar_manage_availability_button'
        }
      : []
  );

export default defineComponent({
  components: {
    ListItem
  },
  props: {
    venueId: {
      type: Number,
      default: null
    },
    hasActiveSpaces: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any) {
    const venueLinks = computed<LinkType[]>(() =>
      links(props.hasActiveSpaces, props.venueId)
    );
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);
    const isOwner = computed<boolean>(
      () => user.value?.role_type === RoleType.Owner
    );

    return { isOwner, venueLinks, BookingRoutes, useGetLocalizedPath };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.vendor-sub-link {
  padding: 24px 15px;
  cursor: pointer;
  &:hover {
    background-color: var.$dark-4;
    box-shadow: var.$shadow-dark-2;
  }
}

.vendor-sub-link-wrapper {
  margin-top: 10px;
  padding: 10px 10px 0 10px;
  li {
    transition: all 0.3s linear;
    &:hover {
      background-color: var.$dark-4;
      box-shadow: var.$shadow-dark-2;
    }
  }
}
</style>
