<template>
  <div v-if="booking" class="notification-booking-overview">
    <section class="notification-booking-overview__schedule">
      <i class="fa-solid fa-clock fa-sm" />
      <span style="margin-left: 5px">
        {{ booking.slot_start | moment('H:mm', timezone) }}
        –
        {{ booking.slot_end | moment('H:mm', timezone) }}
      </span>
    </section>
    <section v-if="booking.space" class="notification-booking-overview-details">
      <img
        v-if="
          booking.space.space_images &&
          booking.space.space_images[0] &&
          booking.space.space_images[0].image_url
        "
        :src="booking.space.space_images[0].image_url"
        :alt="booking.space.internal_name"
        class="notification-booking-overview-details__image"
        loading="lazy"
      />
      <div class="notification-booking-overview-details__info">
        <p>{{ booking.space.internal_name }}</p>
        <span>{{ booking.space.space_description }}</span>
      </div>
      <router-link
        tabindex="-1"
        :to="
          useGetLocalizedPath(`${BookingRoutes.BOOKINGS}/${booking.booking_id}`)
        "
      >
        <WMButton tabindex="0" small icon-class-name="fa-solid fa-list fa-sm">
          <span style="margin-left: 5px">
            {{ $t('notifications.day_overview.details.actions.booking') }}
          </span>
        </WMButton>
      </router-link>
    </section>
    <ListDropdown
      v-if="options"
      class="notification-booking-overview__dropdown"
    >
      <template #header="{ expanded }">
        <p class="notification-booking-overview__dropdown-title">
          {{ $tc('notifications.day_overview.details.title', !expanded) }}
        </p>
      </template>
      <template #items>
        <ul class="notification-booking-overview__list">
          <ListItem
            v-if="options.configuration"
            class="notification-booking-overview__list-item"
            icon-class="fa-solid fa-chair fa-sm"
            :title="
              $t(
                `booking_summary.configurations.${options.configuration.configuration_type.toLowerCase()}.title`
              )
            "
          />
          <ListItem
            class="notification-booking-overview__list-item"
            icon-class="fa-solid fa-person-half-dress fa-sm"
            :title="$tc('booking_summary.attendees', booking.attendees)"
          />
        </ul>
        <div
          v-for="(services, key) in options.facilities"
          :key="services.reference_id"
        >
          <p class="notification-booking-overview-services__title">
            {{
              $t(
                `notifications.day_overview.details.services.${key.toLowerCase()}`
              )
            }}
          </p>

          <ul :key="key" class="notification-booking-overview-services__list">
            <template v-for="item in services">
              <ListItem
                v-if="item"
                :key="item.service_type"
                :icon-class="`fa-solid fa-${$t(
                  `booking_summary.${item.service_type.toLowerCase()}.${
                    item.service_name
                  }.icon`
                )} fa-xs`"
                :title="
                  $tc(
                    `booking_summary.${item.service_type.toLowerCase()}.${
                      item.service_name
                    }.title`,
                    item.quantity
                  )
                "
              />
            </template>
          </ul>
        </div>
        <template v-if="options.customs && options.customs.length">
          <p class="notification-booking-overview-services__title">
            {{ $t(`notifications.day_overview.details.services.custom`) }}
          </p>

          <ul class="notification-booking-overview-services__list">
            <template v-for="item in options.customs">
              <ListItem
                v-if="item"
                :key="item.order_item_id"
                :title="
                  $tc(
                    'notifications.day_overview.details.services.item',
                    item.quantity,
                    { name: item.order_item_name }
                  )
                "
              />
            </template>
          </ul>
        </template>
      </template>
    </ListDropdown>
  </div>
</template>

<script lang="ts">
import { computed, defineComponent } from '@vue/composition-api';
import { Booking } from '@/generated-types/graphql.types';
import ListItem from '@/uikit/ListItem.vue';
import { BookingRoutes } from '@/Booking/booking.const';
import { getBookingOptions, getFacilities } from '@/Booking/utils/bookings';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import ListDropdown from '@/uikit/ListDropdown.vue';

export default defineComponent({
  components: {
    ListDropdown,
    ListItem
  },
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    }
  },
  setup(props) {
    const options = computed(() => {
      const bookingOptions = getBookingOptions(props.booking);
      return {
        configuration: bookingOptions?.configurations?.[0],
        facilities: getFacilities(bookingOptions?.services),
        customs: bookingOptions?.customs
      };
    });

    return {
      options,
      BookingRoutes,
      timezone: globalThis.$timezone,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.notification-booking-overview {
  &__schedule {
    padding: 10px 0;

    span {
      @include mixins.font-14px-20lh-Regular;
      color: var.$dark-1;
    }
  }
  &-services {
    &__title {
      @include mixins.font-12px-18lh-Bold-Upper;
      color: var.$dark-3;
      margin: 28px 0 8px;
    }
  }
  &__dropdown {
    &::v-deep .accordion-section-header {
      border-color: var.$dark-1;
    }
    &-title {
      @include mixins.font-12px-18lh-Bold-Upper;
      @include mixins.flex-start;
      margin-bottom: 8px;
      padding: 15px;
      border-bottom: var.$border-1-dark-1;
    }
  }
  .list-item {
    cursor: default;
  }
  &-details {
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-radius: 4px;
    padding: 15px 22px 15px 15px;
    border: var.$border-1-dark-4;
    &__info {
      flex-grow: 1;
      p {
        @include mixins.font-14px-20lh-Regular;
        font-weight: 500;
        color: var.$dark-1;
        margin-bottom: 2px;
      }
      span {
        @include mixins.font-12px-16lh-Regular;
        color: var.$dark-3;
      }
    }
    &__image {
      height: 52px;
      margin-right: 15px;
    }
  }
}
</style>
