import {
  CalendarDataSpaceAvailability,
  CalendarDataSpaceBooking
} from '@/generated-types/graphql.types';

export type WeekTimeLineType = {
  open: number;
  close: number;
  labels: { label: string; value: number; width: string }[];
};

export type CalendarGridDate = {
  year: number;
  month: number;
  date: number;
  day: number;
  full: string;
  weekModeTitle: string;
};

export type CalendarDayGridTypeBase = {
  data: any[];
  date: CalendarGridDate;
  hasBookings: boolean;
  isCurMonth: boolean;
  isDisabled: boolean;
  isInCurrentWeek: boolean;
  isNextFirstDay: boolean;
  isNextMonth: boolean;
  isPrevLastDay: boolean;
  isPrevMonth: boolean;
  isSelected: boolean;
  isToday: boolean;
};

export type CalendarDayGridType = CalendarDayGridTypeBase & {
  availability: CalendarDataSpaceAvailability[];
  bookings: CalendarDataSpaceBooking[];
};

export type CalendarLimitsType = {
  hasActiveBookings: boolean;
  isFullyClosed: boolean;
  isInAnotherMonth: boolean;
  isInCurrentWeek: boolean;
  isNotWorkingDay: boolean;
  isPartiallyClosed: boolean;
  isToday: boolean;
  isBookingLimitReached: boolean;
  isBeforeBookingMinThreshold: boolean;
  isBeforeBookingMaxThreshold: boolean;
};
