<template>
  <div class="booking-popup" data-booking-popup>
    <div class="booking-popup__header popup-header">
      <p class="popup-header__status">{{ status }}</p>
      <span class="popup-header__booking-id"
        >ID {{ booking.booking_id.toString() }}</span
      >
    </div>
    <div class="booking-popup__secondary-header popup-secondary-header">
      <span class="popup-header__booking-range"
        >{{ slotStartTimeAsString }} - {{ slotEndTimeAsString }}</span
      >
    </div>
    <div class="booking-popup__content space">
      <img
        :src="booking.space_main_image"
        :alt="booking.space_name"
        class="space__image"
        loading="lazy"
      />
      <div class="space__details">
        <p class="space__internal-name">
          {{ booking.space_name }}
        </p>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { computed, defineComponent } from '@vue/composition-api';
import { CalendarDataSpaceBooking } from '@/generated-types/graphql.types';

export default defineComponent({
  props: {
    booking: {
      type: Object as () => CalendarDataSpaceBooking,
      required: true
    },
    status: {
      type: String,
      default: ''
    }
  },
  setup(props) {
    const slotStartTimeAsString = computed(() => {
      return props.booking?.slot_start?.substring(
        props.booking?.slot_start?.indexOf(' ') + 1
      );
    });

    const slotEndTimeAsString = computed(() => {
      return props.booking?.slot_end?.substring(
        props.booking?.slot_end?.indexOf(' ') + 1
      );
    });

    return {
      slotEndTimeAsString,
      slotStartTimeAsString
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.space__internal-name {
  color: var.$dark-3;
}

.booking-popup {
  display: flex;
  visibility: hidden;
  width: 300px;
  flex-direction: column;
  padding: 14px;
  box-shadow: 0 4px 10px rgba(0, 0, 0, 0.18);
  border-radius: 4px;
  z-index: 10;
  background-color: var.$white;

  &__header {
    display: flex;
    justify-content: space-between;
    margin-bottom: 14px;
    align-items: center;
  }

  &__secondary-header {
    display: flex;
    justify-content: center;
    margin-bottom: 14px;
    align-items: center;
  }

  &__content {
    display: flex;
    flex-direction: row;
    border: var.$border-1-gray;
    border-radius: 4px;
    padding: 15px 14px;

    .space {
      &__image {
        width: 72px;
        height: 52px;
        margin-right: 14px;
      }

      &__name {
        line-height: 20px;
        width: 70%;
      }
    }
  }
}

.popup-header {
  &__status {
    font-size: 18px;
    color: var.$dark-1;
    font-weight: 500;
    text-transform: capitalize;
  }

  &__booking-id {
    border-radius: 4px;
    border: var.$border-1-gray;
    padding: 4px 9px;
    font-size: 14px;
    font-weight: 500;
  }

  &__booking-range {
    padding: 4px 9px;
    font-size: 14px;
    font-weight: 500;
  }
}
</style>
