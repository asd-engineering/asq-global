<template>
  <main class="space-availability page">
    <header class="space-availability-header">
      <VenueSelector
        :venues="venues"
        :selected-venue-id="venueId"
        :mode="view"
        :legend="!$mq.phone"
        @input="onVenueSelected"
      />
      <section
        v-if="spaces && spaces.length"
        class="space-availability-selectors"
      >
        <SpaceSelector
          :all-venue-spaces="spaces"
          preselected
          @input="onSpacesSelected"
        />
        <Toggle
          v-if="venueId"
          v-model="view"
          class="space-availability__mode-toggle-view"
        >
          <Option
            :value="CalendarViews.MONTH"
            :label="$t(`common.${CalendarViews.MONTH}`)"
          />
          <Option
            :value="CalendarViews.WEEK"
            :label="$t(`common.${CalendarViews.WEEK}`)"
          />
        </Toggle>
      </section>
    </header>
    <AvailabilityProvider
      v-if="venueId && spaceIds.length && spaces && spaces.length"
      :space-ids="spaceIds"
      :months="months"
      :year="year"
    >
      <template #default="{ spacesCalendarData }">
        <div class="back-btn-wrapper">
          <BackButton
            :fallback="
              useGetLocalizedPath(
                `${BookingRoutes.BOOKINGS}/${BookingRoutes.VENDOR}/${venueId}`
              )
            "
          />
        </div>
        <div
          v-if="view === CalendarViews.WEEK && !$mq.phone"
          class="week-calendar-mode"
        >
          <WMCheckbox
            v-model="fullDayMode"
            class="space-availability__full-day-toggle-view"
            size="medium"
            :inline="false"
            :label="$t('booking.availability.full_day_mode')"
          />
        </div>
        <div class="space-availability__calendar">
          <AvailabilitySaver
            v-if="!($mq && $mq.phone)"
            v-model="selectedSlots"
            :space-ids="spaceIds"
            :all-venue-spaces="spaces"
            :spaces-calendar-data="spacesCalendarData"
            :is-month="view === CalendarViews.MONTH"
          />
          <Calendar
            v-if="view === CalendarViews.MONTH"
            v-model="selectedSlots"
            :spaced-ids="spaceIds"
            :working-time="workingTime"
            :spaces-calendar-data="spacesCalendarData"
            @month="onMonth"
          />
          <WeekCalendar
            v-if="view === CalendarViews.WEEK"
            v-model="selectedSlots"
            :mode="fullDayMode"
            :all-venue-spaces="allVenueSpaces"
            :working-time="workingTime"
            :day="day"
            :spaces-calendar-data="spacesCalendarData"
            :cell-classname="'cell'"
          />
          <AvailabilitySaver
            v-if="$mq && $mq.phone"
            v-model="selectedSlots"
            :space-ids="spaceIds"
            :all-venue-spaces="spaces"
            :spaces-calendar-data="spacesCalendarData"
            :is-month="view === CalendarViews.MONTH"
          />
        </div>
      </template>
    </AvailabilityProvider>
    <EmptyView v-else :venue-id="venueId" has-spaces />
  </main>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  provide,
  ref,
  reactive,
  watch,
  SetupContext
} from '@vue/composition-api';
import VenueSelector from '@/components/VenueSelector.vue';
import SpaceSelector from '@/components/SpaceSelector/SpaceSelector.vue';
import BackButton from '@/components/BackButton.vue';
import AvailabilityProvider from '@/Booking/Availability/components/AvailabilityProvider.vue';
import AvailabilitySaver from '@/Booking/Availability/components/AvailabilitySaver.vue';
import Calendar from '@/Booking/Availability/components/AvailabilityCalendar.vue';
import WeekCalendar from '@/Booking/Availability/components/WeekCalendar.vue';
import Toggle, { Option } from '@/uikit/Toggle.vue';
import {
  useGetVenuesQuery,
  useVenueWorkingTimeQuery
} from '@/generated-types/graphql.types';
import { monthsRange, currentYear, onMonthEvent } from '@/util/dates';
import { WatchQueryFetchPolicy } from 'apollo-client';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { CalendarViews } from '@/Calendar/calendar.const';
import { withAuthQueryHook } from '@/util/hooks';
import EmptyView from '@/components/EmptyView.vue';
import { BookingRoutes } from '@/Booking/booking.const';
import { SlotsType } from '@/typings/general';

export default defineComponent({
  name: 'AvailabilityManagement',
  components: {
    VenueSelector,
    SpaceSelector,
    AvailabilityProvider,
    AvailabilitySaver,
    Calendar,
    WeekCalendar,
    Toggle,
    Option,
    BackButton,
    EmptyView
  },
  setup(_, context: SetupContext) {
    const { root } = context;
    const venueId = ref<number>(0);
    const spaceIds = ref<number[]>([]);
    const allVenueSpaces = ref<any>([]);
    const isCalendarInGuestMode = ref<boolean>(false);
    // Props drilling to deep children: MonthView.vue, WeekView.vue, DayWeekView.vue
    provide('isCalendarInGuestMode', isCalendarInGuestMode);

    // Get all user venues
    const { result: getAllVenues } = withAuthQueryHook(useGetVenuesQuery)(
      {},
      { clientId: 'legacy' }
    );
    const venues = computed(() => getAllVenues.value?.viewerApiKey?.venuesGet);

    const onVenueSelected = (_venueId: number): void => {
      venueId.value = _venueId;
      if (venueId.value !== +root.$route.params.venueId) {
        globalThis.$router.replace({
          params: { venueId: venueId.value },
          query: root.$route.query
        });
      }
    };

    const onSpacesSelected = (_spaceIds: number[]): void => {
      spaceIds.value = _spaceIds;
      globalThis.$router.replace({
        query: { ...root.$route.query, spaces: _spaceIds }
      });
    };

    const view = computed({
      get() {
        return root.$route.query.view;
      },
      set(view) {
        globalThis.$router.replace({
          query: { ...root.$route.query, view }
        });
      }
    });

    // Default view mode is month
    if (!view.value) view.value = CalendarViews.MONTH;

    const day = computed(
      () => globalThis.$store.getters['$_calendar/selectedDay']
    );
    const fullDayMode = ref<boolean>(false);
    const queryVariables = reactive<{ venueId: number }>({
      venueId: +venueId.value
    });
    const queryOptions = reactive<{
      enabled: boolean;
      fetchPolicy: WatchQueryFetchPolicy;
    }>({
      enabled: false,
      fetchPolicy: 'no-cache'
    });

    const { result: venueResult, refetch: refetchVenueResult } =
      useVenueWorkingTimeQuery(
        () => queryVariables,
        () => queryOptions
      );

    const spaces = computed(
      () => venueResult?.value?.specific_venue.venue_spaces
    );

    watch(
      () => spaceIds.value,
      () => {
        if (spaceIds.value.length && spaces.value?.length) {
          allVenueSpaces.value = spaces.value.filter(
            space => space && spaceIds.value.includes(space.space_id)
          );
        }
      },
      { immediate: true }
    );

    watch(
      () => root.$route.params.venueId,
      () => {
        if (+root.$route.params.venueId) {
          venueId.value = +root.$route.params.venueId;
          queryVariables.venueId = venueId.value;
          queryOptions.enabled = true;
          refetchVenueResult(queryVariables);
        }
      },
      { immediate: true }
    );

    const workingTime = computed(
      () => venueResult?.value?.specific_venue?.working_time
    );
    const months = ref<number[]>(monthsRange());
    const year = ref<number>(currentYear);

    const onMonth = (date: number): void => {
      const res = onMonthEvent(date, globalThis.$timezone);
      months.value = res.months;
      year.value = res.year;
    };

    const selectedSlots = ref<SlotsType>({
      slotFrom: null,
      slotTo: null
    });

    return {
      allVenueSpaces,
      day,
      fullDayMode,
      months,
      selectedSlots,
      spaces,
      spaceIds,
      venueId,
      venues,
      view,
      workingTime,
      year,
      BookingRoutes,
      CalendarViews,
      onMonth,
      onSpacesSelected,
      onVenueSelected,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.checkbox {
  @media #{var.$small} {
    padding-top: 0 !important;
    padding-bottom: 0 !important;
  }
}

.space-availability {
  &-header {
    margin-top: 20px;
  }

  &__calendar {
    padding-top: 15px;
    padding-bottom: 30px;
  }

  &-selectors {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 16px 0;
    border-bottom: var.$border-1-dark-4;

    @media #{var.$small} {
      flex-direction: column;
      align-items: center;
      justify-content: center;
    }
  }

  &__mode-toggle-view {
    width: 190px;
    @media #{var.$small} {
      margin-top: 20px;
      width: 100%;
    }
  }

  .back-btn-wrapper {
    float: left;
    margin-top: 20px;

    @media #{var.$small} {
      float: unset;
      margin-top: 0;
      display: flex;
      justify-content: center;
    }
  }

  .week-calendar-mode {
    position: relative;
    float: right;
    margin-top: 20px;

    @media #{var.$small} {
      float: unset;
      display: flex;
      justify-content: center;
    }
    .space-availability__full-day-toggle-view {
      position: absolute;
      width: max-content;
      top: 34px;
      right: 0;
      @media #{var.$small} {
        position: static;
      }
    }

    span {
      font-size: 24px;
    }
  }
}
</style>
