import actions from '@/shared/store-modules/vendor/actions';
import getters from '@/shared/store-modules/vendor/getters';
import mutations from '@/shared/store-modules/vendor/mutations';

const state = (): {
  organisation: null | string;
  venues: string[];
  venueId: null | string;
  spaceDetails: {
    venueId: null | string;
  };
  spaceConfigurations: null | string;
  spaceBookingRules: null | string;
  spaceFacilities: null | string;
  spacePricing: null | string;
  spaceStaticFeatures: string[];
  spaceStaticConfigurations: string[];
  spaceStaticCategories: string[];
  spaceServices: { [key: string]: string };
  venueDetails: null | string;
  venueFeatures: string[];
  venueFacilities: {
    presentFacilities: string[];
    onDemandFacilities: string[];
  };
  venueTags: number[];
  venueCatering: string[];
  venueServices: { [key: string]: string };
  venueWizard: 'MAIN' | string;
  spaceWizard: 'MAIN' | string;
} => ({
  organisation: null,
  venues: [],
  venueId: null,
  spaceDetails: {
    venueId: null
  },
  spaceConfigurations: null,
  spaceBookingRules: null,
  spaceFacilities: null,
  spacePricing: null,
  spaceStaticFeatures: [],
  spaceStaticConfigurations: [],
  spaceStaticCategories: [],
  spaceServices: {},
  venueDetails: null,
  venueFeatures: [],
  venueFacilities: {
    presentFacilities: [],
    onDemandFacilities: []
  },
  venueTags: [],
  venueCatering: [],
  venueServices: {},
  venueWizard: 'MAIN',
  spaceWizard: 'MAIN'
});

export default {
  namespaced: true,
  state,
  actions,
  getters,
  mutations
};
