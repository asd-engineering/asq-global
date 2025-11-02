import { SpaceBookingType } from '@/generated-types/graphql.types';
import { Undefined } from '@/typings/global';

export interface ICitySpace {
  images: Undefined<string>[];
  bookingType: SpaceBookingType;
  venueName: Undefined<string>;
  features: number[];
  activities: number[];
  spaceName: string;
  spaceUrl: string;
  spaceId: number;
  internalName: string;
  halfDayPrice: number;
  spaceSize: number;
  isAfterpayAllowed: boolean;
  organisationRating: number;
  attendees: {
    minGuests: number;
    maxGuests: number;
  };
  isHighlighted: boolean;
  isNew: boolean;
}
