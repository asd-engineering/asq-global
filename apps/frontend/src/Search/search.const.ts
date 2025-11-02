export const DEFAULT_COUNTRY_COORDINATES: {
  lat: number;
  lng: number;
} = {
  lat: 52.2129919,
  lng: 5.2793703
};

export const DEFAULT_PAGE_SIZE: number = 20;

/**
 * Some of the values are not used directly in the code, but are used in the callbacks and loops.
 * Do not remove unused methods
 */
export enum SortMethods {
  RESET = 'resetSort',
  SORT_BY_PRICE_ASC = 'sortByPriceASC',
  SORT_BY_PRICE_DESC = 'sortByPriceDESC',
  SORT_BY_RATING_ASC = 'sortByRatingASC',
  SORT_BY_RATING_DESC = 'sortByRatingDESC',
  SORT_BY_SIZE_ASC = 'sortBySizeASC',
  SORT_BY_SIZE_DESC = 'sortBySizeDESC'
}

export enum SearchRoutes {
  SEARCH = 'search'
}
