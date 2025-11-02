<template>
  <BookingTimelineCard v-if="cancellationReason" class="booking-cancel-reason">
    <div class="booking-cancel-reason__heading">
      <i class="fa-solid fa-face-frown fa-lg booking-cancel-reason__avatar" />
      {{ $t('booking.details.cancel.reason.label') }}
    </div>
    <p class="booking-cancel-reason__text">
      {{ cancellationReason }}
    </p>
  </BookingTimelineCard>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import BookingTimelineCard from '@/Booking/components/BookingTimelineCard.vue';

export default defineComponent({
  components: {
    BookingTimelineCard
  },
  props: {
    cancellationReason: {
      type: String,
      default: ''
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-cancel-reason {
  &__heading {
    display: flex;
    align-items: center;
    justify-content: left;
    @include mixins.font-18px-24lh-Regular;

    font-weight: 500;
  }

  &__avatar {
    width: 34px;
    height: 34px;
    font-size: 20px;
    line-height: 33px;
    text-align: center;
    margin-right: 12px;
    color: var.$blue-1;
  }

  &__text {
    margin-top: 12px;
    @include mixins.font-14px-20lh-Regular;
    color: var.$dark-2;
  }
}
</style>
