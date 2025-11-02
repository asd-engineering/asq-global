import { SpaceBookingType } from '@/generated-types/graphql.types';
import { Nullable, Undefined } from '@/typings/global';

export interface ISocialMedia {
  social_media_id: number;
  social_media_link: string;
}

export interface ICollectionForm {
  id: number;
  slug: Nullable<string>;
  name: Undefined<Nullable<string>>;
  aboutUs: Nullable<string>;
  promo: Nullable<string>;
  website: Nullable<string>;
  logo: Undefined<Nullable<string>>;
  logoId: Nullable<number>;
  socialMedia: ISocialMedia[];
  isActivated: boolean;
}

export interface ISpaceCard {
  spaceUrl: string;
  spaceName: string;
  internalName: string;
  venueId: number;
  images: string[];
  halfDayPrice: Nullable<number>;
  bookingType: SpaceBookingType;
  venueName: string;
  isAfterpayAllowed: boolean;
  attendees: {
    minGuests?: Nullable<number>;
    maxGuests?: Nullable<number>;
  };
}
