<template>
  <section v-if="value" class="notification-day-overview">
    <Label class="notification-day-overview__date" color="black">
      {{ new Date() | moment('ddd, D MMM') }}
    </Label>
    <h1>{{ $t('notifications.day_overview.title') }}</h1>
    <hr />
    <template
      v-if="value.day_overview_bookings && value.day_overview_bookings.length"
    >
      <NotificationBookingOverview
        v-for="booking in value.day_overview_bookings"
        :key="booking.booking_id"
        :booking="booking"
      />
    </template>
  </section>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { EventNotification } from '@/generated-types/graphql.types';
import NotificationBookingOverview from '@/Notifications/components/NotificationBookingOverview.vue';
import Label from '@/uikit/Label.vue';

export default defineComponent({
  components: {
    NotificationBookingOverview,
    Label
  },
  props: {
    value: {
      type: Object as () => EventNotification,
      default: null
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.notification-day-overview {
  width: 100%;
  hr {
    margin-top: 14px;
    margin-bottom: 2px;
    border-color: var.$dark-1;
  }
  &__date {
    @include mixins.font-12px-18lh-Bold-Upper;
    padding: 2px 8px;
    margin-bottom: 12px;
  }
}
</style>
