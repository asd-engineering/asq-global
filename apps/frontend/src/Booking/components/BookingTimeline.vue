<template>
  <section
    v-if="bookingTimeline && bookingTimeline.length"
    class="booking-timeline"
  >
    <header>
      <h3 class="booking-timeline__heading">
        {{ $t('booking.details.timeline.timeline_header') }}
      </h3>
      <i class="fa-solid fa-clock-rotate-left fa-lg" />
    </header>
    <ul class="booking-timeline__list">
      <ListItem v-for="[item, value] in bookingTimeline" :key="item">
        <template #main-content>
          <span
            :class="{
              'timeline-danger': item === TimelineActions.OVERDUE_PAYMENT
            }"
            >{{
              $tc(`booking.details.timeline.${item.toLowerCase()}`, userType, {
                time: value && getRelativeTime(value)
              })
            }}</span
          >
        </template>
      </ListItem>
    </ul>
  </section>
</template>

<script lang="ts">
import { defineComponent, computed, SetupContext } from '@vue/composition-api';
import useUserRoles, {
  UseUserRolesType
} from '@/shared/composables/useUserRoles';
import { getRelativeTime } from '@/util/dates';
import { TimelineActions } from '@/Booking/booking.const';
import ListItem from '@/uikit/ListItem.vue';

export default defineComponent({
  components: {
    ListItem
  },
  props: {
    timeline: {
      type: Object as () => TimelineActions[],
      default: null
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const roles: UseUserRolesType = useUserRoles();
    const bookingTimeline = computed(() => {
      return Object.entries(props.timeline)?.filter(
        ([key, value]) =>
          value && root.$te(`booking.details.timeline.${key.toLowerCase()}`)
      );
    });

    return {
      userType: computed(() => +roles.value.VENDOR + 1),
      getRelativeTime,
      bookingTimeline,
      TimelineActions
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-timeline {
  border: var.$border-2-dark-4;
  padding: 20px;
  border-radius: 4px;
  .list-item::v-deep {
    &:last-child {
      border-bottom: 0;
      padding-bottom: 0;
    }
  }
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 10px;
    h3 {
      @include mixins.font-20px-26lh-Regular;
    }
    i {
      font-size: 22px;
    }
  }
}

.timeline-danger {
  color: var.$red-1;
}
</style>
