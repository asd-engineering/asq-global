<template>
  <div v-if="closedSlot" class="space-closed">
    <Popover :offset="[0, 20]">
      <div
        class="space-closed-slots"
        :style="{
          left: `calc(${timeline.offset} + 2px)`,
          width: `calc(${timeline.width} - 4px)`
        }"
      >
        <i :class="`fa-solid fa-lock fa-xs`" />
      </div>
      <div slot="content" class="popover-content">
        <div class="popover-content__title">
          {{
            closedSlot.slot_name ||
            $t('booking.availability.legend.week.week-closed')
          }}
          <br />
          ({{ slotStartTimeAsString }} - {{ slotEndTimeAsString }})
        </div>
        <div
          v-if="closedSlot.slot_description"
          class="popover-content__description"
          v-html="closedSlot.slot_description"
        />
      </div>
    </Popover>
  </div>
</template>

<script lang="ts">
import { computed, defineComponent } from '@vue/composition-api';
import { timelineLength, timelineOffset } from '@/Booking/utils/schedule';
import Popover from '@/components/Popover.vue';
import { CalendarDataSpaceAvailability } from '@/generated-types/graphql.types';

export default defineComponent({
  components: {
    Popover
  },
  props: {
    closedSlot: {
      type: Object as () => CalendarDataSpaceAvailability,
      default: null
    },
    schedule: {
      type: Object as () => { close: number; open: number },
      default: null
    }
  },
  setup(props) {
    const timeline = computed(() => {
      const labelStart = props.closedSlot.closed_labels[0];
      const labelEnd =
        props.closedSlot.closed_labels[
          props.closedSlot.closed_labels.length - 1
        ];

      return {
        offset: timelineOffset(props.schedule, {
          slot_start: labelStart,
          slot_end: labelEnd
        }),
        width: timelineLength(props.schedule, {
          slot_start: labelStart,
          slot_end: labelEnd
        })
      };
    });

    const slotStartTimeAsString = computed(() => {
      return props.closedSlot?.slot_from?.substring(
        props.closedSlot?.slot_from?.indexOf(' ') + 1
      );
    });

    const slotEndTimeAsString = computed(() => {
      return props.closedSlot?.slot_to?.substring(
        props.closedSlot?.slot_to?.indexOf(' ') + 1
      );
    });

    return {
      slotEndTimeAsString,
      slotStartTimeAsString,
      timeline
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.space-closed-slots {
  box-sizing: border-box;
  position: absolute;
  top: 5px;
  left: 0;
  height: 24px;
  border-radius: 4px;
  background: repeating-linear-gradient(
      -45deg,
      transparent,
      transparent 0.35rem,
      var.$dark-3 0.05rem,
      var.$dark-4 0.55rem
    ),
    repeating-linear-gradient(
      45deg,
      transparent,
      transparent 0.35rem,
      var.$dark-3 0.05rem,
      var.$dark-4 0.55rem
    );
  display: flex;
  align-items: center;
  justify-content: flex-end;
  padding-right: 5px;
  border: var.$border-1-dark-4;
}
.popover-content {
  &__title {
    font-size: 18px;
    color: var.$dark-1;
    font-weight: 500;
    text-transform: capitalize;
    text-align: center;
  }

  &__description {
    border-top: var.$border-1-dark-4;
    margin-top: 8px;
    padding-top: 8px;
  }
}
.space-closed {
  ::v-deep .popover {
    &-content {
      width: auto;
      max-width: 300px;
    }
  }
}
</style>
