import VenueSearchModel from '@/shared/models/venue/VenueSearchModel';
import { defaultFilter } from '@/shared/store-modules/venue/const';

// SET Venues after find method
const SET_VENUES = (state: any, { venues }: any): void => {
  if (!venues.length) return;
  state.venues = [
    ...state.venues,
    ...venues.map(venue => {
      const model: any = new VenueSearchModel();
      model.loadFromAPI(venue);
      model.setSpaces({
        venue,
        venueId: model.id,
        activitiesList: state.activities,
        venueUrl: model.venueUrl
      });
      return model;
    })
  ];
};

// SET Loading Venues
const SET_LOADING_VENUES = (state: any, bool: any): void => {
  state.loadingVenues = bool;
};

//CLEAR VENUES for new search request
const CLEAR_VENUES = (state: any): void => {
  state.venues = [];
};

// Categories aka activities?
const SET_ACTIVITIES = (state: any, activities: any): void => {
  state.activities = activities;
};

const SET_FILTER = (state: any, filter: any): void => {
  state.filter = filter;
};

const SET_FILTER_TIME = (state: any, time: any): void => {
  state.filter.time = time;
};

const SET_FILTER_ACTIVITY = (state: any, activities: any): void => {
  state.filter.activities = activities;
};

const SET_FILTER_PRICE = (state: any, price: any): void => {
  state.filter.price.value = price;
};

const SET_FILTER_FACILITY = (state: any, facilities: any): void => {
  state.filter.facilities = facilities;
};

const SET_FILTER_FEATURE = (state: any, features: any): void => {
  state.filter.features = features;
};

const SET_FILTER_DIRECT_BOOKING = (
  state: any,
  isDirectBooking: boolean
): void => {
  state.filter.isDirectBooking = isDirectBooking;
};

const SET_FILTER_MORE = (state: any, more: any): void => {
  state.filter.more = more;
};

const SET_FILTER_SEARCH_KEY = (state: any, searchKey: any): void => {
  state.filter.searchKey = searchKey;
  state.filter.address = [];
};

const SET_FILTER_SEARCH_KEY_ADDRESS = (
  state: any,
  { searchKey, address }: any
): void => {
  state.filter.searchKey = searchKey;
  if (address) {
    state.filter.address = [...address];
  } else {
    state.filter.address = [];
  }
};

const RESET_FILTER = (state: any): void => {
  state.filter = JSON.parse(JSON.stringify(defaultFilter));
};

const SET_MAP_API = (state: any, mapAPI: any): void => {
  state.map_data.mapAPI = mapAPI;
};

export default {
  SET_FILTER,
  SET_FILTER_TIME,
  SET_FILTER_ACTIVITY,
  SET_FILTER_PRICE,
  SET_FILTER_FACILITY,
  SET_FILTER_FEATURE,
  SET_FILTER_DIRECT_BOOKING,
  SET_FILTER_MORE,
  SET_FILTER_SEARCH_KEY,
  SET_FILTER_SEARCH_KEY_ADDRESS,
  RESET_FILTER,
  SET_MAP_API,
  SET_VENUES,
  SET_ACTIVITIES,
  CLEAR_VENUES,
  SET_LOADING_VENUES
};
