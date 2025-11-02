import {
  venueFeatureKeys,
  spaceFeatureKeys,
  defaultImages
} from '@/shared/store-modules/venue/const';
import { flatten, map } from 'lodash';

const searchKey = (state: any): any => state.filter.searchKey;

const venues = (state: any): any => state.venues;

const spaces = (state: any): any[] =>
  flatten(map(state.venues, (venue: any) => venue.spaces));

const activities = (state: any): any => state.activities;

const filteredVenues = (state: any): any => venues(state);

const filteredSpaces = (state: any): any => spaces(state);

const filter = (state: any): any => {
  const filterCopy: any = { ...state.filter };
  const allPrices: number[] = filteredSpaces(state)
    .map((space: any) => space.price)
    .sort((a: number, b: number) => a - b);
  const prices: number[] = [];
  const counts: number[] = [];
  let prev: number = -1;
  for (let i: number = 0; i < allPrices.length; i += 1) {
    if (allPrices[i] !== prev) {
      prices.push(allPrices[i]);
      counts.push(1);
    } else {
      counts[counts.length - 1] += 1;
    }
    prev = allPrices[i];
  }
  filterCopy.price.prices = prices;
  filterCopy.price.counts = counts;
  if (filterCopy.price.value[1] === 0) {
    filterCopy.price.value[1] = prices.length - 1;
  }
  return filterCopy;
};

const availableFeatures = (state: any): string[] => {
  const features: string[] = [];
  const filtered: any[] = filteredVenues(state);
  venueFeatureKeys.forEach((key: string): void => {
    if (filtered.some((venue: any): boolean => venue.features[key] === true)) {
      features.push(key);
    }
  });
  spaceFeatureKeys.forEach((key: string): void => {
    if (
      filtered.some((venue: any) =>
        venue.spaces.some((space: any): boolean => space.features[key] === true)
      )
    ) {
      features.push(key);
    }
  });
  return features;
};

const mapAPI = (state: any): any => state.map_data.mapAPI;

const getSpaceById =
  (state: any) =>
  (id: string): any =>
    filteredSpaces(state).find((space: any): boolean => space.id === id);

const spaceImagesById =
  (_state: any) =>
  (_id: string): any[] =>
    defaultImages;

const venueImagesById = (_state: any) => (_id: any) => defaultImages;

export default {
  activities,
  filter,
  searchKey,
  filteredSpaces,
  venues,
  spaces,
  filteredVenues,
  availableFeatures,
  mapAPI,
  getSpaceById,
  spaceImagesById,
  venueImagesById
};
