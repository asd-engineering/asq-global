<template>
  <div>
    <Accordion
      v-for="section in sections"
      :key="section.key"
      :disabled="section.isDisabled"
      :is-collapsed="
        !section.defaultCollapsed
          ? section.isDisabled
          : section.defaultCollapsed
      "
    >
      <template #header="headerProps">
        <i :class="`fa-solid fa-${section.header.icon} fa-lg header-icon`" />
        <span class="header-title">{{ $t(section.header.title) }}</span>
        <i
          class="fa-solid fa-chevron-down fa-xs header-arrow"
          :class="{ collapsed: headerProps.collapsed }"
        />
      </template>
      <template #body>
        <BookedItem
          v-for="(bookings, date) in section.data"
          :key="date"
          :date="date"
          :bookings="bookings"
          :mode="mode"
        />
      </template>
    </Accordion>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed } from '@vue/composition-api';
import Accordion from '@/components/Accordion.vue';
import BookedItem from '@/Booking/components/BookedItem.vue';
import { BookingDetailsViewMode, BookingTypes } from '@/Booking/booking.const';

const sections = [
  {
    header: {
      title: 'booking.user_bookings.booking_types.upcoming',
      icon: 'circle-check'
    },
    key: BookingTypes.UPCOMING,
    data: null,
    defaultCollapsed: false
  },
  {
    header: {
      title: 'booking.user_bookings.booking_types.requests',
      icon: 'circle-question'
    },
    key: BookingTypes.REQUESTS,
    data: null,
    defaultCollapsed: true
  },
  {
    header: {
      title: 'booking.user_bookings.booking_types.reservations',
      icon: 'clock'
    },
    key: BookingTypes.RESERVATIONS,
    data: null,
    defaultCollapsed: true
  },
  {
    header: {
      title: 'booking.user_bookings.booking_types.archived',
      icon: 'box-archive'
    },
    key: BookingTypes.ARCHIVED,
    data: null,
    defaultCollapsed: true
  }
];
export default defineComponent({
  components: {
    BookedItem,
    Accordion
  },
  props: {
    data: {
      type: Object,
      default: () => {}
    },
    mode: {
      type: String as () => BookingDetailsViewMode,
      default: BookingDetailsViewMode.CUSTOMER
    }
  },
  setup(props) {
    const dataSections = computed(() =>
      sections.map(({ key, ...section }) => ({
        ...section,
        key,
        data: props.data[key],
        isDisabled: props.data[key]
          ? !Object.keys(props.data[key]).length
          : true
      }))
    );
    return {
      sections: dataSections
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.header-icon {
  margin-right: 14px;
  color: var.$dark-3;
}

.header-arrow {
  margin-left: auto;
  transition: transform 0.3s ease;
  &:not(.collapsed) {
    transform: rotate(180deg);
  }
}

.header-title {
  font-size: 20px;
}
</style>
