import {
  SpacesListItem,
  VenueFindResponseHitsListItem,
  VenueFindFiltersInput
} from '@/generated-types/graphql.types';
import { Nullable } from '@/typings/global';

export type Slots = { slotFrom: Nullable<number>; slotTo: Nullable<number> };

export type SpaceCard = SpacesListItem &
  Pick<VenueFindResponseHitsListItem, 'venueId' | 'venueName' | 'venueUrl'>;

export type HomePageSearchFiltersType = Pick<
  VenueFindFiltersInput,
  'slotFrom' | 'slotTo' | 'isSocial' | 'attendees' | 'search'
>;

export type ExtendedSearchFiltersType = {
  lat: Nullable<number>;
  lng: Nullable<number>;
} & VenueFindFiltersInput;

export type SimilaritySuggestionType = {
  label: string;
  icon: string;
};
