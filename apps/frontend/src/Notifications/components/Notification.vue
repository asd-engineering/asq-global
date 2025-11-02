<template>
  <div
    :class="['notification', { unread: !value.is_read }]"
    @mouseover="readNotification"
    @click="[redirectToBooking(), readNotificationOnHover()]"
  >
    <template v-if="!$slots.default">
      <p class="notification__info">
        <span v-if="!($mq && $mq.phone) && value.booking">
          {{ $t(`notifications.notification.title`) }}
        </span>

        <span v-if="value.booking" class="notification__booking-id"
          >ID {{ value.booking.booking_id }}</span
        >
        <span class="notification__info-type">
          <template v-if="$mq && $mq.phone && value.booking">
            {{ $t(`notifications.notification.title`) }}
          </template>
          {{
            $t(`notifications.notification.type.${value.event_name}`, {
              slot_start: bookingDate
            })
          }}
        </span>
      </p>
      <i
        tabindex="0"
        class="fa-solid fa-xmark fa-lg notification__remove"
        @keyup.space="$emit('remove', value)"
        @keyup.enter="$emit('remove', value)"
        @click.stop="$emit('remove', value)"
      />
    </template>
    <slot v-else />
  </div>
</template>

<script lang="ts">
import { defineComponent, computed } from '@vue/composition-api';
import { EventNotification } from '@/generated-types/graphql.types';
import debounce from 'lodash/debounce';
import { unixFormatted } from '@/util/dates';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { BookingRoutes } from '@/Booking/booking.const';

export default defineComponent({
  props: {
    value: {
      type: Object as () => EventNotification,
      default: () => {}
    }
  },
  setup(props, { emit }) {
    const readNotification = () => {
      if (!props.value?.is_read) emit('read', props.value);
    };

    const redirectToBooking = () => {
      if (props.value?.booking) {
        globalThis.$router.push(
          useGetLocalizedPath(
            `${BookingRoutes.BOOKINGS}/${props.value.booking.booking_id}`
          )
        );
      }
    };

    const bookingDate = computed<string>(() =>
      unixFormatted(props.value?.booking?.slot_start || 0, 'll')
    );

    return {
      bookingDate,
      readNotification: debounce(readNotification, 500),
      readNotificationOnHover: readNotification,
      redirectToBooking
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.notification {
  border-radius: 4px;
  border: var.$border-2-dark-4;
  padding: 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  position: relative;
  cursor: pointer;
  &:hover,
  &:focus-within {
    box-shadow: var.$shadow-dark-2;
  }

  &.unread {
    &::before {
      content: '';
      position: absolute;
      left: 5px;
      top: 6px;
      width: 8px;
      height: 8px;
      background-color: var.$red-1;
      border-radius: 50%;
    }
  }

  @media #{var.$small} {
    align-items: flex-start;
  }

  &__info {
    @include mixins.font-20px-26lh-Regular;
    overflow: hidden;
    white-space: nowrap;
    text-overflow: ellipsis;

    @media #{var.$small} {
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      justify-content: flex-start;
      white-space: initial;

      &-type {
        margin-top: 12px;
      }
    }
  }
  &__booking-id {
    display: inline-block;
    border-radius: 4px;
    border: var.$border-1-dark-4;
    padding: 3px 12px;
    margin: 0 5px;
    @include mixins.font-14px-20lh-Regular;
    font-weight: 500;

    @media #{var.$small} {
      margin: 0;
    }
  }
  &__remove {
    color: var.$dark-3;
    font-size: 24px;
    cursor: pointer;
    &:focus,
    &:hover {
      color: var.$dark-2;
    }
  }
}
</style>
