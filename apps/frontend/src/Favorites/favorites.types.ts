import { SpaceBookingType } from '@/generated-types/graphql.types';

export type SpaceType = {
  images: string[];
  bookingType: SpaceBookingType;
  venueName: string;
  features: number[];
  activities: number[];
  spaceName: string;
  spaceUrl: string;
  spaceId: number;
  internalName: string;
  halfDayPrice: number;
  spaceSize: number;
  isAfterpayAllowed: boolean;
  attendees: { minGuests: number; maxGuests: number };
  cityName: string;
  cityUrl: string;
  organisationRating: number;
  isNew: boolean;
  isFavorite: boolean;
};
