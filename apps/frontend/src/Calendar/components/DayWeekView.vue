<template>
  <div
    class="availability-day-wrapper"
    @mouseover="updateVerticalLineDisplay('block')"
    @mouseleave="updateVerticalLineDisplay('none')"
  >
    <div
      :class="[
        'day-name',
        {
          'is-selected': item.isSelected
        }
      ]"
    >
      <span>{{ item.date.weekModeTitle }}</span>
    </div>
    <div
      v-if="!$mq.phone && allVenueSpaces && allVenueSpaces.length > 1"
      :class="[
        'spaces-ids',
        {
          'is-selected': item.isSelected
        }
      ]"
    >
      <div
        v-for="(_space, index) in allVenueSpaces"
        :key="index"
        class="space-part"
        :style="{ 'min-height': allVenueSpaces.length === 1 ? '34px' : '24px' }"
      >
        #{{ _space.space_reference }}
        <span v-if="_space.internal_name" class="space-name">{{
          _space.internal_name
        }}</span>
      </div>
    </div>

    <div
      ref="dayGrid"
      class="day-grid"
      @mouseup="onDragEnd"
      @mouseleave="onDragEnd"
    >
      <DragSelect attribute="labelValue" class="cells" @change="dragSelected">
        <div
          v-for="(d, index) in schedule.labels.slice(
            0,
            schedule.labels.length - 1
          )"
          :key="d.value"
          :labelValue="d.value"
          :style="{ width: d.width }"
          :class="['cell', getCellClass(d.value)]"
          @mouseover="onMouseEnterCalendarCell(d)"
          @mouseleave="onMouseLeaveCalendarCell"
        >
          <div
            v-for="(s, i) in allVenueSpaces"
            :key="i"
            :class="[
              'space-part',
              {
                closed:
                  pastSlots[index] ||
                  bookBeforeMinSlots[index] ||
                  !bookBeforeMaxSlots[index],
                disabled:
                  (!pastSlots[index] &&
                    ((availabilitySlots[s.space_id]
                      ? availabilitySlots[s.space_id][index].closed
                      : false) ||
                      (!venueIsOpened(d.value) &&
                        (availabilitySlots[s.space_id]
                          ? !availabilitySlots[s.space_id][index].opened
                          : true)))) ||
                  (isCalendarInGuestMode &&
                    (bookingsSlots[s.space_id]
                      ? bookingsSlots[s.space_id][index].closed
                      : false)) ||
                  isBookingLimitReached
              }
            ]"
            :style="{
              'min-height': allVenueSpaces.length === 1 ? '34px' : '24px'
            }"
          ></div>
        </div>
      </DragSelect>
      <div v-if="item.isDisabled" class="venue-closed" />
      <div ref="verticalLine" class="vertical-line">
        <span class="vertical-line__text">{{ verticalLineText }}</span>
        <div class="vertical-line__line"></div>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  inject,
  onMounted,
  onUnmounted,
  onUpdated,
  reactive,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import DragSelect from 'drag-select-vue';
import {
  isPastSlot,
  slotIsClosed,
  isAfterBookBeforeMinimumThreshold,
  isBeforeBookBeforeMaximumThreshold
} from '@/util/dates';
import { groupBy, forOwn } from 'lodash';
import {
  Space,
  WorkingTime,
  BookingStatus
} from '@/generated-types/graphql.types';
import { Nullable, Undefined } from '@/typings/global';
import { CalendarDayGridType } from '@/Calendar/calendar.types';

export default defineComponent({
  components: {
    DragSelect
  },
  props: {
    item: {
      type: Object as () => CalendarDayGridType,
      default: () => {}
    },
    schedule: {
      type: Object as () => any,
      default: () => ({})
    },
    workingTime: {
      type: Array as () => WorkingTime[],
      default: () => [] as WorkingTime[]
    },
    date: {
      type: Object as () => any,
      default: () => {}
    },
    wtMode: {
      type: Boolean,
      default: false
    },
    allVenueSpaces: {
      type: Array as () => Space[],
      default: () => [] as Space[]
    }
  },
  setup(props, context: SetupContext) {
    const { emit } = context;

    // Props drilling from AvailabilityManagement.vue, CalendarBlock.vue or VendorDashboardProvider.vue
    const isCalendarInGuestMode = inject('isCalendarInGuestMode');

    const range = (start: number, end: number): string[] => {
      return Array<string>(end - start + 1)
        .fill('')
        .map((_, idx) => String((start + idx) * 30));
    };

    const selectedSlots = ref<string[]>(
      props.date.time.from
        ? range(props.date.time.from / 30, props.date.time.to / 30)
        : []
    );

    // Availability grouped by space id
    const availabilityBySpaceId = computed(() =>
      groupBy(props.item.availability, item => item?.space_id)
    );
    // Bookings grouped by space id
    const bookingsBySpaceId = computed(() =>
      groupBy(props.item.bookings, item => item?.space_id)
    );
    // Venue working time
    const venueWorkingTime = computed(() =>
      props.workingTime.find(el => el.week_day === props.item.date.day)
    );
    // Unavailable past slots
    const pastSlots = computed(() => {
      return props.schedule.labels.map(el =>
        isPastSlot(el.value, props.item.date.full)
      );
    });
    // Slots that are disabled because of the BOOK_BEFORE_MIN business rule (only for guest mode)
    const bookBeforeMinSlots = computed(() => {
      const threshold = props.allVenueSpaces[0].book_before_min_th;
      return props.schedule.labels.map(el =>
        isCalendarInGuestMode.value
          ? !isAfterBookBeforeMinimumThreshold(
              `${props.item.date.full} ${el.label}`,
              threshold
            )
          : false
      );
    });

    // Slots that are disabled because of the BOOK_BEFORE_MAX business rule (only for guest mode)
    const bookBeforeMaxSlots = computed(() => {
      const threshold = props.allVenueSpaces[0].book_before_max_th;
      return props.schedule.labels.map(el =>
        isCalendarInGuestMode.value
          ? isBeforeBookBeforeMaximumThreshold(
              `${props.item.date.full} ${el.label}`,
              threshold
            )
          : true
      );
    });

    const checkLabelAvailabilityStatus = (
      spaceId: number,
      label: number,
      isOpened: boolean
    ): boolean => {
      const spaceAvailability = availabilityBySpaceId.value[spaceId];
      if (!spaceAvailability || !spaceAvailability.length) return false;

      const availability = spaceAvailability.filter(slot => {
        const slotDateAsString = slot?.slot_from?.substring(
          0,
          slot?.slot_from.indexOf(' ')
        );
        return (
          slot.is_opened === isOpened &&
          props.item.date.full === slotDateAsString
        );
      });
      if (!availability || !availability.length) return false;

      const isLabelInAvailability = availability.filter(slot =>
        // Exclude upper boundary
        slot.closed_labels?.slice(0, -1).includes(label)
      );

      return !!isLabelInAvailability.length || false;
    };

    // Availability slots grouped by closed and opened property
    const availabilitySlots = computed(() => {
      const res = {};
      forOwn(availabilityBySpaceId.value, (_, spaceId) => {
        res[spaceId] = props.schedule.labels.map(label => {
          return {
            label: label,
            closed: checkLabelAvailabilityStatus(
              Number(spaceId),
              label.value,
              false
            ),
            opened: checkLabelAvailabilityStatus(
              Number(spaceId),
              label.value,
              true
            )
          };
        });
      });
      return res;
    });

    const checkLabelBookingStatus = (
      spaceId: number,
      label: number
    ): boolean => {
      const spaceBookings = bookingsBySpaceId.value[spaceId];
      if (!spaceBookings || !spaceBookings.length) return false;

      const bookings = spaceBookings.filter(booking => {
        const bookingDateAsString = booking?.slot_start?.substring(
          0,
          booking?.slot_start.indexOf(' ')
        );
        const allowedStatuses = [
          BookingStatus.Paid,
          BookingStatus.Pending,
          BookingStatus.PaymentProcessing
        ] as BookingStatus[];
        return (
          props.item.date.full === bookingDateAsString &&
          allowedStatuses.includes(booking.booking_status)
        );
      });
      if (!bookings || !bookings.length) return false;

      const isLabelBooked = bookings.filter(booking =>
        // Exclude upper boundary
        booking.closed_labels?.slice(0, -1).includes(label)
      );

      return !!isLabelBooked.length || false;
    };

    // Booked slots grouped by closed property
    const bookingsSlots = computed(() => {
      const res = {};
      forOwn(bookingsBySpaceId.value, (_, spaceId) => {
        res[spaceId] = props.schedule.labels.map(label => {
          return {
            label: label,
            closed: checkLabelBookingStatus(Number(spaceId), label.value),
            opened: false
          };
        });
      });
      return res;
    });

    watch(
      availabilityBySpaceId,
      val => {
        if (val && !isCalendarInGuestMode.value) {
          // Clear selected slots after new availability is created
          selectedSlots.value = [];
        }
      },
      { immediate: true }
    );

    watch(
      () => [props.date.time.from, props.date.time.to],
      ([from, to]) => {
        if (from < to && props.date.day === props.item.date.full) {
          selectedSlots.value = range(from / 30, to / 30);
          selectedSlots.value.pop();
        } else {
          selectedSlots.value = [];
        }
      },
      { immediate: true }
    );

    // Check if the venue is opened at current time slot
    const venueIsOpened = (slot: number) => {
      return (
        (venueWorkingTime.value &&
          venueWorkingTime.value?.open_time <= slot &&
          slot < venueWorkingTime.value?.close_time) ||
        false
      );
    };

    /**
     * Adding selected class names for slot when selecting time range
     * @param slot
     */
    const getCellClass = (slot: number | string): string[] => {
      let normalizedSlot: string =
        typeof slot === 'number' ? slot.toString() : slot;

      const classes: string[] = [];
      if (selectedSlots.value.includes(normalizedSlot))
        classes.push('cell-selected');
      if (selectedSlots.value[0] === normalizedSlot) classes.push('cell-first');
      if (
        selectedSlots.value[selectedSlots.value.length - 1] === normalizedSlot
      )
        classes.push('cell-last');
      return classes;
    };

    const cellSizeWidth = ref<Nullable<number>>(null);

    const handleCellSizeWidth = (): void => {
      const spacePartElements: HTMLCollection =
        document.getElementsByClassName('space-part');
      if (!spacePartElements.length) return;

      cellSizeWidth.value = document
        .getElementsByClassName('space-part')[10]
        .getBoundingClientRect().width;
    };

    onMounted(() => {
      handleCellSizeWidth();
      emit('onResize', cellSizeWidth.value);
      window.addEventListener('resize', handleCellSizeWidth);
      selectedSlots.value.forEach(el => getCellClass(el));
    });

    onUpdated(() => {
      handleCellSizeWidth();
      window.addEventListener('resize', handleCellSizeWidth);
    });

    onUnmounted(() => {
      window.removeEventListener('resize', handleCellSizeWidth);
    });

    watch(
      () => cellSizeWidth.value,
      val => {
        emit('onResize', val);
      }
    );

    /**
      Check if the booking limit for the day is reached. If it is, the day is fully closed (only for the space page /
      guest mode).
      - when the bookings array is empty, the day is not closed as there are no bookings made yet;
      - when the space booking limit is 0, the day is not closed as the space has no booking number limit;
      - only active bookings count (paid, reserved, reserved and waiting for payment);
     **/
    const isBookingLimitReached = computed<boolean>(() => {
      if (!isCalendarInGuestMode.value || !props.item.bookings?.length)
        return false;

      const bookingLimit = props.item.bookings[0].booking_limit || 0;
      if (bookingLimit === 0) return false;

      const activeBookings = props.item.bookings.filter(
        booking =>
          booking.booking_status === BookingStatus.Paid ||
          booking.booking_status === BookingStatus.Pending ||
          booking.booking_status === BookingStatus.PaymentProcessing
      );

      return activeBookings.length >= bookingLimit;
    });

    /*
      Unavailable slots for drag-n-drop selection:
      - booked slots;
      - slots closed by the host in the dashboard;
      - not working days;
      - when the day booking limit is reached;
      - when it's too early to book (BOOK_BEFORE_MIN rule);
      - when it's too late to book (BOOK_BEFORE_MAX rule);
     */
    const slotIsUnavailable = (slot: string): boolean => {
      const isSlotBooked = !!bookingsSlots.value[
        props.allVenueSpaces[0].space_id
      ]?.find(_slot => String(_slot.label.value) === slot && _slot.closed);
      const isSlotClosedInAvailability = !!availabilitySlots.value[
        props.allVenueSpaces[0].space_id
      ]?.find(_slot => String(_slot.label.value) === slot && _slot.closed);
      const isVenueClosed = !venueIsOpened(Number(slot));
      const isSlotOpenedInAvailability = !!availabilitySlots.value[
        props.allVenueSpaces[0].space_id
      ]?.find(_slot => String(_slot.label.value) === slot && _slot.opened);
      const isEarlyToBook = !!props.schedule.labels.find(
        (label, index) =>
          label.value === Number(slot) && bookBeforeMinSlots.value[index]
      );
      const isLateToBook = !!props.schedule.labels.find(
        (label, index) =>
          label.value === Number(slot) && !bookBeforeMaxSlots.value[index]
      );

      return (
        isSlotBooked ||
        isSlotClosedInAvailability ||
        (props.item.isDisabled && !isSlotOpenedInAvailability) ||
        (isVenueClosed && !isSlotOpenedInAvailability) ||
        isBookingLimitReached.value ||
        isLateToBook ||
        isEarlyToBook
      );
    };

    const clientMove = reactive({ prev: [], curr: [] });

    // Creating an array of selected time slots
    const dragSelected = (arr: Array<string>) => {
      let res;
      if (
        props.date.day === props.item.date.full &&
        +arr[0] <= props.date.time.to &&
        +arr[0] > props.date.time.from
      ) {
        clientMove.prev = clientMove.curr;
        clientMove.curr = arr;
        const correctedTimeArr = [];
        let start = props.date.time.from;
        const end =
          +clientMove.prev[0] > +clientMove.curr[0]
            ? +arr[0]
            : +arr[arr.length - 1];
        while (start <= end) {
          correctedTimeArr.push(start.toString());
          start += 30;
        }
        res = correctedTimeArr;
      } else {
        res = arr;
      }
      if (slotIsClosed(props.item.date.full, res[0])) return;
      if (
        isCalendarInGuestMode.value &&
        (slotIsUnavailable(res[0]) || slotIsUnavailable(res[res.length - 1]))
      )
        return;

      selectedSlots.value = res;
    };

    /**
     * Vertical line block
     */
    const dayGrid = ref<Undefined<HTMLDivElement>>(undefined);
    const verticalLine = ref<Undefined<HTMLDivElement>>(undefined);
    const verticalLineText = ref<string>('');

    /**
     * Handle mouse move event inside the calendar grid.
     * Display vertical line and set its position when the mouse cursor enters the calendar grid.
     * The line position is calculated based on the mouse cursor position minus 5px to prevent mouse click on the
     * line itself instead of the calendar slot.
     * @param e - mouse event
     * @returns void
     */
    const handleMouseMove = (e: MouseEvent): void => {
      if (!dayGrid.value || !verticalLine.value) return;

      const rect = dayGrid.value.getBoundingClientRect();
      const x = e.clientX - rect.left - 5;
      verticalLine.value.style.display = 'block';
      verticalLine.value.style.left = `${x}px`;
    };

    /**
     * Handle mouse enter event on the calendar cell.
     * @param day - calendar cell data
     * Set vertical line text and add mouse move event listener.
     * @returns void
     */
    const onMouseEnterCalendarCell = (day: any): void => {
      verticalLineText.value = day.label;
      document.addEventListener('mousemove', handleMouseMove);
    };

    /**
     * Handle mouse leave event on the calendar cell.
     * Remove mouse move event listener.
     * @returns void
     */
    const onMouseLeaveCalendarCell = (): void => {
      document.removeEventListener('mousemove', handleMouseMove);
    };
    /**
     * End of vertical line block
     */

    /**
     * Emit selected slots ONLY after the drag-n-drop selection is finished.
     * This prevents emitting the selected slots on every drag-n-drop event.
     */
    const onDragEnd = (): void => {
      if (!selectedSlots.value.length) return;
      emit('change', props.item.date.full);
      emit('selected', selectedSlots.value);
    };

    const updateVerticalLineDisplay = (style: 'block' | 'none'): void => {
      if (!verticalLine.value) return;

      verticalLine.value.style.display = style;
    };

    return {
      availabilitySlots,
      bookBeforeMaxSlots,
      bookBeforeMinSlots,
      bookingsSlots,
      dayGrid,
      isBookingLimitReached,
      isCalendarInGuestMode,
      pastSlots,
      verticalLine,
      verticalLineText,
      dragSelected,
      getCellClass,
      onDragEnd,
      onMouseEnterCalendarCell,
      onMouseLeaveCalendarCell,
      updateVerticalLineDisplay,
      venueIsOpened
    };
  },
  data() {
    return {
      selected: [],
      slotsAvailability: []
    };
  }
});
</script>
<style lang="scss">
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.availability-day-wrapper {
  display: flex;
  align-items: center;
  min-height: 34px;
  height: auto;
  width: 100%;
  position: relative;

  .vertical-line {
    position: absolute;
    width: 1px;
    height: 100%;
    top: 0;
    left: 0;
    display: none;

    &__line {
      width: 1px;
      height: 100%;
      background-color: var.$red-2;
    }

    &__text {
      position: absolute;
      color: var.$red-2;
      top: -15px;
      left: -17px;
      font-weight: bold;
    }
  }

  .space-part {
    height: 22px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    border-bottom: var.$border-1-gray;

    .selection-required-popover {
      z-index: 9999;
      width: 200px;
      text-align: center;
      background-color: var.$white;
      box-shadow: var.$shadow-dark-2;
      border-radius: 4px;
      padding: 14px;
      color: var.$dark-1;
    }

    .space-name {
      display: none;
    }

    &:hover {
      .space-name {
        display: block;
        position: absolute;
        background: var.$white;
        padding: 2px;
        z-index: 9;
      }
    }
  }

  .spaces-ids {
    display: flex;
    width: 70px;
    flex-direction: column;
    color: var.$dark-3;
  }

  .is-selected {
    color: var.$dark-1;
    font-weight: 500;
  }

  .day-name {
    height: 100%;
    display: flex;
    align-items: center;
    border-right: 1px dashed var.$gray-border;
    @include mixins.font-12px-16lh-Regular;
    width: 120px;
    flex-shrink: 0;
    text-transform: uppercase;
    padding-left: 12px;
    font-weight: bold;
    font-size: 12px;
    color: var.$dark-3;

    @media #{var.$small} {
      text-align: center;
      padding-left: 0;
    }

    &.is {
      &-selected {
        color: var.$dark-1;
      }
    }

    span {
      @media #{var.$small} {
        width: 100%;
      }
    }
  }

  .day-grid {
    height: 100%;
    width: 100%;
    position: relative;

    .venue-closed {
      position: absolute;
      top: 30%;
      left: 40%;
      font-size: 15px;
      font-weight: bold;
      text-transform: uppercase;
      background: var.$white;
      padding: 1px;
    }

    .cells {
      width: 100%;
      height: 100%;
      display: flex;
      align-items: center;

      .cell {
        display: flex;
        width: 100%;
        flex-direction: column;
        height: 100%;
        @include mixins.font-12px-16lh-Regular;
        font-weight: 500;
        color: var.$dark-3;
        text-align: left;
        cursor: move;

        &:first-child {
          border-left: var.$border-1-gray;

          &.no-border {
            border-color: transparent;
          }
        }

        &:last-child {
          border-right: var.$border-1-dark-3 !important;
          @media #{var.$small} {
            border-right: var.$border-1-gray !important;
          }

          &.no-border {
            border-color: transparent !important;
          }
        }

        &:nth-child(even) {
          border-right: 1px dashed var.$gray-border;

          &.no-border {
            border-color: transparent;
          }
        }

        &:nth-child(odd) {
          &.no-border {
            border-color: transparent;
          }
        }

        &-selected {
          height: 80%;
          border-color: var.$blue-1 !important;
          background-color: var.$blue-1 !important;
          background: none;
          box-shadow: 0 4px 18px rgba(0, 159, 227, 0.2);

          .space-part {
            border-bottom: var.$blue-1 !important;
            background: none;
          }
        }

        &-unavailable {
          border: none;
        }

        &-booked {
          cursor: default;
          height: 80%;
          border: none !important;
          background-color: var.$dark-4;
        }

        &-last {
          border-radius: 0 4px 4px 0;
        }

        &-first {
          border-top-left-radius: 4px;
          border-bottom-left-radius: 4px;
        }
      }
    }
  }

  .closed {
    height: 100%;
    display: flex;
    justify-content: center;
    align-items: center;
    pointer-events: none;
    border-color: var.$white;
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
  }

  .disabled {
    display: flex;
    justify-content: center;
    align-items: center;
    border: transparent !important;
    pointer-events: none;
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
    text-transform: uppercase;
    font-weight: 500;
    color: var.$dark-1;
  }

  @media #{var.$small} {
    height: auto;
    align-items: flex-start;
    flex-wrap: wrap;
    &.no-border {
      .day-name {
        display: none;
      }
    }
    .day-name {
      display: flex;
      align-items: center;
      width: 100%;
      height: 32px;
      border: var.$border-1-gray;
    }
    .day-grid {
      height: 100%;
      flex: 0 0 100%;
      width: 100%;
      border: var.$border-1-gray;
    }
    .spaces-ids {
      flex: 0 0 70px;
    }
    .space-part {
      height: 34px;
    }
  }

  .content-icon {
    @include mixins.font-18px-24lh-Regular;
    flex: 1;
    text-align: right;
  }
}
</style>
