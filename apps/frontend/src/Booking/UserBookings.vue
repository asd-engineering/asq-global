<template>
  <main>
    <h2 class="title">{{ $t('booking.user_bookings.title') }}</h2>
    <div v-if="!loading">
      <BookingsSummary v-if="hasBookings" :data="bookingsSummaryData" dots />
      <Tip v-else>
        <i class="fa-solid fa-circle-exclamation fa-lg tip-icon" />
        <p>{{ $t('booking.user_bookings.tip_text') }}</p>
      </Tip>

      <div class="date-filter-container">
        <div class="date-inputs">
          <WMButton
            v-if="$mq.desktop"
            small
            icon-class-name="fa-solid fa-chevron-left fa-lg"
            @click="navigateWeek(-1)"
          />
          <div class="input-wrapper">
            <InputHeader :title="$t('booking.user_bookings.from_date')" />
            <DatePicker
              v-model="fromDate"
              format="DD-MM-YYYY"
              value-type="DD-MM-YYYY"
              :show-time-panel="false"
              :editable="false"
              :clearable="false"
              :disabled-date="disableUnavailableFromDates"
              :lang="datePickerLocale"
            />
          </div>
          <div class="input-wrapper">
            <InputHeader :title="$t('booking.user_bookings.to_date')" />
            <DatePicker
              v-model="toDate"
              format="DD-MM-YYYY"
              value-type="DD-MM-YYYY"
              :show-time-panel="false"
              :editable="false"
              :clearable="false"
              :disabled-date="disableUnavailableToDates"
              :lang="datePickerLocale"
            />
          </div>
          <WMButton
            v-if="$mq.desktop"
            small
            icon-class-name="fa-solid fa-chevron-right fa-lg"
            @click="navigateWeek(1)"
          />
          <div class="filter-actions">
            <WMButton
              v-if="!$mq.desktop"
              small
              icon-class-name="fa-solid fa-chevron-left fa-lg"
              @click="navigateWeek(-1)"
            />
            <WMButton
              data-gtm="booking_overview_apply_range_filter"
              small
              :disabled="!isDateRangeValid || isDefaultRange"
              icon-class-name="fa-solid fa-check fa-xs"
              @click="applyDateFilter"
            >
              <span style="margin-left: 5px">{{
                !isDefaultRange && isDateRangeValid
                  ? $t('common.apply')
                  : $t('common.applied')
              }}</span>
            </WMButton>
            <WMButton
              small
              color="accent"
              :disabled="isDefaultRange"
              icon-class-name="fa-solid fa-repeat fa-xs"
              @click="resetDateFilter"
            >
              <span style="margin-left: 5px">{{ $t('common.reset') }}</span>
            </WMButton>
            <WMButton
              v-if="!$mq.desktop"
              small
              icon-class-name="fa-solid fa-chevron-right fa-lg"
              @click="navigateWeek(1)"
            />
          </div>
        </div>
        <div v-if="dateError" class="date-error">
          {{ dateError }}
        </div>
      </div>
      <BookingsAccordion :data="accordionBookingsData" />
    </div>
    <div v-else><PageLoadingBar /></div>
  </main>
</template>

<script lang="ts">
import DatePicker from 'vue2-datepicker';
import 'vue2-datepicker/index.css';
import {
  defineComponent,
  reactive,
  ref,
  computed,
  SetupContext,
  onMounted
} from '@vue/composition-api';
import Tip from '@/uikit/Tip.vue';
import BookingsAccordion from '@/Booking/components/BookingsAccordion.vue';
import BookingsSummary from '@/Booking/components/BookingsSummary.vue';
import PageLoadingBar from '@/shared/components/PageLoadingBar.vue';
import InputHeader from '@/components/InputHeader.vue';
import {
  BookingOverviewFiltersInput,
  useAllUserBookingsQuery
} from '@/generated-types/graphql.types';
import {
  mapBookings,
  getBookingsSummaryData,
  groupBookingsByDate
} from '@/Booking/utils/bookings';

export default defineComponent({
  name: 'CustomerBookings',
  components: {
    DatePicker,
    InputHeader,
    Tip,
    BookingsSummary,
    BookingsAccordion,
    PageLoadingBar
  },
  setup(_, context: SetupContext) {
    const { root } = context;

    const datePickerLocale = {
      formatLocale: {
        firstDayOfWeek: 1
      }
    };

    function formatDate(date: Date) {
      const day = String(date.getDate()).padStart(2, '0');
      const month = String(date.getMonth() + 1).padStart(2, '0');
      const year = date.getFullYear();
      return `${day}-${month}-${year}`;
    }

    function getCurrentWeekBoundaries() {
      const now = new Date();
      const currentDay = now.getDay();
      const startDate = new Date(now);
      const endDate = new Date(now);

      // get current week Monday
      const diff = currentDay === 0 ? -6 : 1 - currentDay;
      startDate.setDate(now.getDate() + diff);

      // get current week Sunday
      endDate.setDate(startDate.getDate() + 6);

      return {
        start: formatDate(startDate),
        end: formatDate(endDate)
      };
    }

    const weekBoundaries = ref(getCurrentWeekBoundaries());
    const fromDate = ref(weekBoundaries.value.start);
    const toDate = ref(weekBoundaries.value.end);
    const dateError = ref('');

    const queryVariables = reactive<{ filters?: BookingOverviewFiltersInput }>({
      filters: {
        date_start: fromDate.value,
        date_end: toDate.value
      }
    });
    const queryOptions = reactive<{
      enabled: boolean;
      fetchPolicy: string;
    }>({
      enabled: false,
      fetchPolicy: 'no-cache'
    });
    const { result, loading, refetch } = useAllUserBookingsQuery(
      queryVariables,
      queryOptions
    );

    const isDefaultRange = computed(() => {
      return (
        fromDate.value === weekBoundaries.value.start &&
        toDate.value === weekBoundaries.value.end
      );
    });

    const isValidDateFormat = (dateStr: string): boolean => {
      const regex = /^(\d{2})-(\d{2})-(\d{4})$/;
      const match = dateStr.match(regex);

      if (!match) return false;

      const day = parseInt(match[1], 10);
      const month = parseInt(match[2], 10);
      const year = parseInt(match[3], 10);

      if (month < 1 || month > 12) return false;
      if (day < 1 || day > 31) return false;
      if (year < 2000 || year > 3000) return false;

      const date = new Date(year, month - 1, day);
      return (
        date.getDate() === day &&
        date.getMonth() === month - 1 &&
        date.getFullYear() === year
      );
    };

    const parseDate = (dateStr: string): Date | null => {
      if (!isValidDateFormat(dateStr)) return null;
      const [day, month, year] = dateStr.split('-').map(Number);
      return new Date(year, month - 1, day);
    };

    const validateDateRange = () => {
      const fromDateObj = parseDate(fromDate.value);
      const toDateObj = parseDate(toDate.value);

      if (!fromDateObj || !toDateObj) {
        dateError.value = root.$i18n.t(
          'booking.user_bookings.invalid_date_format'
        );
        return false;
      }

      if (fromDateObj > toDateObj) {
        dateError.value = root.$i18n.t(
          'booking.user_bookings.invalid_date_range'
        );
        return false;
      }

      dateError.value = '';
      return true;
    };

    const isDateRangeValid = computed(() => {
      return validateDateRange() && dateError.value === '';
    });

    const applyDateFilter = () => {
      if (!isDateRangeValid.value) return;

      queryVariables.filters = {
        date_start: fromDate.value,
        date_end: toDate.value
      };
      refetch(queryVariables);

      weekBoundaries.value.start = fromDate.value;
      weekBoundaries.value.end = toDate.value;
    };

    const navigateWeek = (direction: number) => {
      const fromDateObj = parseDate(fromDate.value);
      const toDateObj = parseDate(toDate.value);

      if (!fromDateObj || !toDateObj) return;

      const diff = direction === 1 ? 7 : -7;

      fromDateObj.setDate(fromDateObj.getDate() + diff);
      toDateObj.setDate(toDateObj.getDate() + diff);
      fromDate.value = formatDate(fromDateObj);
      toDate.value = formatDate(toDateObj);
    };

    const bookings = computed(() => result.value?.get_bookings || []);
    const bookingsByType = computed(() => mapBookings(bookings.value));
    const accordionBookingsData = computed(() =>
      groupBookingsByDate(bookingsByType.value)
    );
    const bookingsSummaryData = computed(() =>
      getBookingsSummaryData(bookingsByType.value)
    );
    const hasBookings = computed(() => !!bookings.value.length);

    function resetDateFilter() {
      const currentWeek = getCurrentWeekBoundaries();
      fromDate.value = currentWeek.start;
      toDate.value = currentWeek.end;
      dateError.value = '';
    }

    function disableUnavailableFromDates(date: Date) {
      const minDate = new Date(2019, 0, 1);
      return date < minDate;
    }

    function disableUnavailableToDates(date: Date) {
      const maxDate = new Date(2100, 11, 31);
      const fromDateObj = parseDate(fromDate.value);
      return date < fromDateObj || date > maxDate;
    }

    onMounted(() => {
      queryOptions.enabled = true;
      refetch(queryVariables);
    });

    return {
      accordionBookingsData,
      bookingsSummaryData,
      dateError,
      datePickerLocale,
      fromDate,
      hasBookings,
      isDateRangeValid,
      isDefaultRange,
      loading,
      toDate,
      applyDateFilter,
      disableUnavailableFromDates,
      disableUnavailableToDates,
      navigateWeek,
      resetDateFilter,
      validateDateRange
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.tip-container {
  justify-content: center;

  .tip-icon {
    color: var.$red-1;
    margin-right: 10px;
  }
}

.title {
  font-size: 28px;
  font-weight: 900;
  margin-bottom: 28px;

  @media #{var.$small-s} {
    margin-top: 28px;
  }
}

.header-icon {
  margin-right: 14px;
}

.header-arrow {
  margin-left: auto;
  transition: transform 0.3s ease;

  &:not(.collapsed) {
    transform: rotate(180deg);
  }
}

.header-title {
  font-size: 20px;
}

.date-filter-container {
  margin: 24px 0;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.date-inputs {
  display: flex;
  flex-direction: row;
  align-items: flex-end;
  gap: 16px;
  flex-wrap: wrap;
  justify-content: center;

  @media #{var.$medium}, #{var.$small} {
    flex-direction: column;
    align-items: center;
  }
}

.date-error {
  color: var.$red-1;
  font-size: 12px;
  margin-top: 8px;
  text-align: center;
}

.filter-actions {
  display: flex;
  flex-direction: row;
  gap: 8px;
}

.input-wrapper {
  display: flex;
  flex-direction: column;
  align-items: center;
}
</style>
