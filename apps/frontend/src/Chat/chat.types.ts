import { Booking, Space, Venue } from '@/generated-types/graphql.types';

export type ChatDialog = {
  id: string;
  space?: Pick<Space, 'space_id'>;
  booking?: Pick<Booking, 'booking_id'>;
  venue?: Pick<Venue, 'venue_id'>;
  name: string;
  image?: string;
};
