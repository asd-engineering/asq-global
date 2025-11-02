<template>
  <p v-if="booking && action && action.type">
    <DeadlineCountdownTimer
      :deadline="action.deadline"
      :title="`booking.details.timeline.actions.${action.type.toLowerCase()}`"
    />
  </p>
</template>

<script lang="ts">
import { computed, defineComponent } from '@vue/composition-api';
import { Booking } from '@/generated-types/graphql.types';
import { getBookingTimeline } from '@/Booking/utils/bookings';
import useUserRoles, {
  UseUserRolesType
} from '@/shared/composables/useUserRoles';
import DeadlineCountdownTimer from '@/components/DeadlineCountdownTimer.vue';

export default defineComponent({
  components: {
    DeadlineCountdownTimer
  },
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    }
  },
  setup(props) {
    const roles: UseUserRolesType = useUserRoles();
    const timeline = computed(() =>
      getBookingTimeline(props.booking, roles.value.VENDOR)
    );
    const action = computed<any>(() => {
      const [type, deadline] = timeline.value
        ? Object.entries(timeline.value).filter(
            ([_, value]) => typeof value === 'number'
          )[0] ?? []
        : [];
      return {
        type,
        deadline
      };
    });

    return {
      action,
      timeline
    };
  }
});
</script>
