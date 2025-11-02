import { BookingStatus } from '@/generated-types/graphql.types';

enum BookingStatusExtend {
  Confirmed = 'CONFIRMED',
  Unpaid = 'UNPAID'
}

export const ExtendedBookingStatus = {
  ...BookingStatusExtend,
  ...BookingStatus
};

export type ExtendedBookingStatus = BookingStatus | BookingStatusExtend;
