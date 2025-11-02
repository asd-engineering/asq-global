<template>
  <div class="bookings page">
    <CalendarSync
      v-if="calendarSyncOpen"
      v-scroll-lock="calendarSyncOpen"
      :venue="data.venueId"
      :code="code"
      :code-loaded="authCodeLoaded"
      :state="state"
      :space-id="space"
      @close="modalClose"
      @synced="codeExpired"
      @firstLoad="firstLoadAuthCode"
    />
    <OfferSpaceSelector
      v-if="offerModal"
      v-scroll-lock="offerModal"
      :venue-id="data.venueId"
      @close="offerModal = false"
    />
    <div v-if="data.venueId" class="side column">
      <div class="sticky-side">
        <VenueCalendar
          mode="month"
          :venue-formatted-schedule="currentVenueFormattedSchedule"
          size="small"
          :start-date="startDate"
          :spaces="spaces"
          :spaces-calendar-data="spacesCalendarData"
        />
        <Sidebar v-model="sidebarOpened">
          <Links
            :venue-id="data.venueId"
            :has-active-spaces="spaces ? spaces.length > 0 : false"
            @sync="calendarSync"
            @offer="offerModal = true"
          />
        </Sidebar>
      </div>
    </div>
    <div v-if="data.venueId" class="bookings-content column">
      <div
        v-if="
          !spacesLoading &&
          currentVenueFormattedSchedule &&
          currentVenueWorkingTime
        "
        class="bookings-content__wrapper"
      >
        <Header
          :value="value"
          :class="{ absolute: !(spaces && spaces.length) }"
          :venues-list="venues"
          :showed-spaces-count="spaces ? spaces.length : 0"
          @input="val => $emit('input', val)"
        />
        <div v-if="spaces && spaces.length" class="dashboard-spaces">
          <div v-if="!spacesLoading">
            <div class="bookings-content--summary">
              <BookingsSummary
                v-if="bookings && bookings.length"
                :dots="true"
                :data="bookingsSummaryData"
              />
              <Tip v-else>
                <i class="fa-solid fa-circle-exclamation fa-lg tip-icon" />
                <p>{{ $t('vendor_bookings.tip_text') }}</p>
              </Tip>
            </div>
            <CalendarModule
              :schedule="currentVenueFormattedSchedule"
              :work-time="currentVenueWorkingTime"
              :spaces="spaces"
              :spaces-calendar-data="spacesCalendarData"
            />
          </div>
          <div v-else><Spinner /></div>
        </div>
        <div v-else class="dashboard-no-spaces">
          <EmptyView :venue-id="data.venueId" />
        </div>
      </div>
      <div v-else><Spinner /></div>
    </div>
  </div>
</template>

<script lang="ts">
import {
  computed,
  ref,
  defineComponent,
  watch,
  provide,
  reactive,
  SetupContext
} from '@vue/composition-api';
import {
  useGetSpacesByVenueIdQuery,
  useVenueQuery,
  BookingStatus,
  useGetSpacesCalendarDataQuery,
  CalendarDataSpaceBooking,
  OrderStateType
} from '@/generated-types/graphql.types';
import { withAuthQueryHook } from '@/util/hooks';
import Sidebar from '@/components/Sidebar.vue';
import VenueCalendar from '@/Booking/VendorBookings/components/VenueCalendar.vue';
import Links from '@/Booking/VendorBookings/components/Links.vue';
import Header from '@/Booking/VendorBookings/components/Header.vue';
import Spinner from '@/uikit/Spinner.vue';
import Tip from '@/uikit/Tip.vue';
import BookingsSummary from '@/Booking/components/BookingsSummary.vue';
import { BookingDetailsViewMode, BookingTypes } from '@/Booking/booking.const';
import CalendarModule from '@/Calendar/components/Calendar.vue';
import EmptyView from '@/components/EmptyView.vue';
import CalendarSync from '@/Booking/VendorBookings/components/CalendarSync.vue';
import { now, unixTs } from '@/util/dates';
import OfferSpaceSelector from '@/Booking/VendorBookings/components/OfferSpaceSelector.vue';
import { getFormattedSchedule } from '@/Booking/utils/bookings';
import { WatchQueryFetchPolicy } from 'apollo-client';
import { groupBy } from 'lodash';
import { Nullable, Undefined } from '@/typings/global';

const getSpacesByVenueId = withAuthQueryHook(useGetSpacesByVenueIdQuery);

type BookingsByType = {
  [P in BookingTypes]: CalendarDataSpaceBooking[];
};

export default defineComponent({
  name: 'VendorDashboardProvider',
  components: {
    VenueCalendar,
    Sidebar,
    Links,
    Header,
    Spinner,
    Tip,
    BookingsSummary,
    CalendarModule,
    EmptyView,
    CalendarSync,
    OfferSpaceSelector
  },
  props: {
    venues: {
      type: Array,
      default: () => []
    },
    data: {
      type: Object,
      default: () => {}
    },
    value: {
      type: Object,
      default: () => {}
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const currentVenueFormattedSchedule = ref<null | any>(null);
    const month = ref<number>(0);
    const year = ref<number>(now.year());
    const calendarSyncOpen = ref<boolean>(props.value.isAgendaModalOpened);
    const sidebarOpened = ref<boolean>(false);
    const query = root.$route.query;
    const codeVal = ref<boolean>(false);
    const authCodeLoaded = ref<boolean>(false);
    const offerModal = ref<boolean>(false);
    const startDate = computed<Date>(() => unixTs(props.value.day).toDate());
    const isCalendarInGuestMode = ref<boolean>(false);

    // Props drilling to deep children: MonthView.vue, WeekView.vue, DayWeekView.vue
    provide('isCalendarInGuestMode', isCalendarInGuestMode);

    const {
      result: spacesResult,
      loading: spacesLoading,
      refetch: refetchSpaces
    } = getSpacesByVenueId(
      { token: '', venueId: +props.data.venueId },
      {
        clientId: 'legacy',
        errorPolicy: 'all'
      }
    );

    const spaces = computed(
      () => spacesResult.value?.viewerApiKey?.getSpacesByVenueId
    );

    const spacesCalendarDataVariables = reactive<{
      months: Nullable<number[]>;
      spaceIds: Nullable<number[]>;
      year: number;
      venueId: Nullable<number>;
      week: Nullable<number>;
    }>({
      months: null,
      spaceIds: null,
      year: globalThis.$moment.year,
      venueId: null,
      week: null
    });
    const spacesCalendarDataOptions = reactive<{
      enabled: boolean;
      fetchPolicy: WatchQueryFetchPolicy;
    }>({
      enabled: false,
      fetchPolicy: 'no-cache'
    });
    const {
      result: getSpacesCalendarData,
      refetch: refetchSpacesCalendarData
    } = useGetSpacesCalendarDataQuery(
      spacesCalendarDataVariables,
      spacesCalendarDataOptions
    );

    const spacesCalendarData = computed(() => {
      return getSpacesCalendarData?.value?.get_spaces_calendar_data;
    });

    const bookings = computed<Undefined<Nullable<CalendarDataSpaceBooking>>[]>(
      () => {
        return (
          spacesCalendarData?.value
            ?.filter(
              day => day?.space_bookings && day.space_bookings.length > 0
            )
            .map(day => day?.space_bookings)
            .flat() || []
        );
      }
    );

    const bookingsSummaryData = computed(() => {
      const bookingsGroupedByStatus: {
        [P in BookingStatus]?: CalendarDataSpaceBooking[];
      } = groupBy(bookings.value, booking => booking?.booking_status) as any;

      const bookingsByType: BookingsByType = {
        [BookingTypes.REQUESTS]: new Array<CalendarDataSpaceBooking>().concat(
          bookingsGroupedByStatus.PENDING?.filter(
            booking =>
              booking?.order_state === OrderStateType.HostApproval ||
              booking?.order_state === OrderStateType.CustomerApproval
          ) ?? []
        ),
        [BookingTypes.UPCOMING]: new Array<CalendarDataSpaceBooking>().concat(
          bookingsGroupedByStatus.PAID?.filter(
            booking => booking.booking_status === BookingStatus.Paid
          ) ?? []
        ),
        [BookingTypes.RESERVATIONS]:
          new Array<CalendarDataSpaceBooking>().concat(
            bookingsGroupedByStatus.PENDING?.filter(
              booking =>
                booking?.order_state === OrderStateType.PaymentPending ||
                booking?.order_state === OrderStateType.PaymentFailed
            ) ?? []
          ),
        [BookingTypes.ARCHIVED]: new Array<CalendarDataSpaceBooking>().concat(
          bookingsGroupedByStatus.PASSED ?? [],
          bookingsGroupedByStatus.EXPIRED ?? [],
          bookingsGroupedByStatus.CANCELLED ?? [],
          bookingsGroupedByStatus.DECLINED ?? []
        )
      };

      return Object.entries(bookingsByType)
        .filter(([key]) => key !== BookingTypes.ARCHIVED)
        .map(([key, value]) => ({
          bookingsType: key,
          bookingsCount: value.length
        }));
    });

    const venueQueryVariables = reactive<{ venueId: number }>({
      venueId: +props.data.venueId!
    });
    const venueQueryOptions = reactive<{ enabled: boolean }>({
      enabled: false
    });

    const { result: venueResult, refetch: refetchVenueResult } = useVenueQuery(
      () => venueQueryVariables,
      () => venueQueryOptions
    );
    const venue = computed(() => venueResult?.value?.specific_venue);
    const currentVenueWorkingTime = computed(
      () => venue.value?.working_time || []
    );

    const calendarSync = (): void => {
      calendarSyncOpen.value = true;
      emit('openCalendarModal');
    };

    const codeExpired = (): void => {
      codeVal.value = true;
    };

    if (query.state) {
      calendarSyncOpen.value = true;
    }

    watch(
      () => props.data.venueId,
      (newId, oldId) => {
        if (newId && newId !== oldId) {
          // re-fetch venue details
          venueQueryVariables.venueId = newId;
          venueQueryOptions.enabled = true;
          refetchVenueResult(venueQueryVariables);

          // re-fetch venue spaces
          refetchSpaces({ token: '', venueId: newId });
        } else {
          venueQueryOptions.enabled = false;
        }
      },
      { immediate: true }
    );

    watch(
      () => props.value,
      ({ venueId, day }) => {
        if (venueId && day) {
          month.value = unixTs(day).month() + 1; // months in Moment().month() start with 0
          year.value = unixTs(day).year();

          spacesCalendarDataVariables.venueId = venueId;
          spacesCalendarDataVariables.months = [month.value];
          spacesCalendarDataVariables.year = year.value;
          spacesCalendarDataOptions.enabled = !!venueId;
          refetchSpacesCalendarData(spacesCalendarDataVariables);
        }
      },
      { immediate: true }
    );

    watch(
      () => currentVenueWorkingTime.value,
      () => {
        if (currentVenueWorkingTime.value) {
          currentVenueFormattedSchedule.value = getFormattedSchedule(
            currentVenueWorkingTime.value
          );
          currentVenueFormattedSchedule.value.timezone = globalThis.$timezone;
        }
      },
      { immediate: true }
    );

    const firstLoadAuthCode = (event: any): void => {
      authCodeLoaded.value = event;
      if (!event) codeVal.value = true;
    };

    const modalClose = (): void => {
      calendarSyncOpen.value = false;
      emit('closeCalendarModal');
    };

    return {
      authCodeLoaded,
      bookings,
      bookingsSummaryData,
      calendarSyncOpen,
      code: computed(() => (!codeVal.value ? query.code : '')),
      currentVenueFormattedSchedule,
      currentVenueWorkingTime,
      sidebarOpened,
      space: computed(() => query.space),
      spaces,
      spacesLoading,
      startDate,
      state: computed(() => query.state),
      BookingDetailsViewMode,
      calendarSync,
      codeExpired,
      firstLoadAuthCode,
      modalClose,
      offerModal,
      spacesCalendarData
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.bookings {
  display: flex;

  @media #{var.$small} {
    flex-direction: column;
    padding-top: 16px;
    align-items: center;
  }

  &-content {
    padding-left: 40px;
    flex: 2;

    &__wrapper {
      @media #{var.$small} {
        width: 100%;
      }
    }

    @media #{var.$small} {
      display: flex;
      width: 100%;
      text-align: center;
    }

    .absolute {
      position: absolute;

      @media #{var.$small} {
        margin-top: 0;
        width: 100%;
      }
    }

    &--summary {
      margin-top: 24px;
      margin-bottom: 20px;

      .tip-container {
        justify-content: center;

        .tip-icon {
          color: var.$red-1;
          margin-right: 10px;
        }
      }
    }

    .dashboard-no-spaces {
      padding-top: 120px;

      @media #{var.$small} {
        padding-top: 80px;
      }
    }
  }

  & &-content {
    @media #{var.$small} {
      padding-left: 0;
    }
  }

  .side {
    flex: 0 1 372px;

    @media #{var.$small} {
      display: flex;
      width: 100%;
    }

    .sticky-side {
      position: sticky;
      top: 20px;
      display: flex;
      flex-direction: column;

      @media #{var.$medium} {
        flex-basis: 1;
      }

      @media #{var.$small} {
        display: flex;
        flex-basis: auto;
        justify-content: center;
        width: 100%;
      }
    }
  }
}
</style>
