import { get, isEmpty, keys, pickBy } from 'lodash';
import LocalDB from '@/shared/services/db';
import {
  addSpaceConfigurations,
  addSpaceFacilities,
  addSpaceFeatures,
  addSpaceImages,
  attachVenueFeatures,
  attachVenueImages as attachVenueImagesViaApi,
  attachVenueServices,
  createSpace as createSpaceViaApi,
  createVenue as createVenueViaApi,
  loadOrganisation as loadOrganisationViaApi,
  loadSpaceCategories,
  loadSpaceConfigurations,
  loadSpaceFeatures,
  loadSpaceServices as loadSpaceServicesViaApi,
  loadSpaceStaticServices,
  // loadSpacesList,
  loadVenue as loadVenueViaApi,
  loadVenueFeatures as loadVenueFeaturesViaApi,
  loadVenueImage,
  loadVenueServices as loadVenueServicesViaApi,
  loadVenuesList as loadVenuesListViaApi,
  saveOrganisation as saveOrganisationViaApi,
  removeSpace as removeSpaceViaApi,
  removeVenue as removeVenueViaApi,
  updateVenue as updateVenueViaApi
} from '@/shared/api-modules/vendor.api';
import OrganisationDetailsForm from '@/pages/vendor/onboarding/organisation-details/forms/OrganisationDetailsForm';
import VenueDetailsForm from '@/pages/vendor/venue/details/forms/VenueDetailsForm';
import ServiceModel from '@/shared/models/common/ServiceModel';
import { FEATURES_ICONS } from '@/shared/const';
import { transformWorkingTime } from '@/util/utils';
import { Nullable } from '@/typings/global';
import { computed } from '@vue/composition-api';

const initVendor = async (
  { dispatch }: { dispatch: any },
  throwUp: boolean = false
): Promise<any> => {
  const user = dispatch('$_app/loadUser', {}, { root: true });
  const organisation = await dispatch('loadOrganisation', throwUp);
  if (organisation) {
    return Promise.all([
      user,
      organisation,
      dispatch('loadVenuesList'),
      dispatch('loadVenueFeatures'),
      dispatch('loadVenueServices'),
      dispatch('loadFromStorage')
    ]);
  }
};

const initSpecificVenueDetails = async (
  { dispatch }: { dispatch: Function },
  venueId: string,
  throwUp: boolean = false
): Promise<any> => {
  return Promise.all([
    dispatch('loadVenue', venueId),
    dispatch('loadVenueFeatures'),
    dispatch('loadVenueServices'),
    dispatch('loadFromStorage')
  ]);
};

const initStaticSpaceData = ({
  dispatch
}: {
  dispatch: (action: string) => Promise<void>;
}): Promise<any> =>
  Promise.all([
    dispatch('loadSpaceFromStorage'),
    dispatch('loadSpaceStaticFeatures'),
    dispatch('loadSpaceStaticCategories'),
    dispatch('loadSpaceStaticConfigurations')
  ]);

// 1. ORGANISATION BLOCK
const saveOrganisation = async (_: any, form: any): Promise<any> =>
  saveOrganisationViaApi(form);
// END OF ORGANISATION BLOCK

// 2. VENUE BLOCK
const createVenue = async ({ state }: { state: any }): Promise<any> => {
  const { venueDetails, venueServices } = state;
  const { facilities, catering } = venueServices;
  const allFacilities: FacilityType[] = [
    ...facilities.onDemandFacilities,
    ...facilities.presentFacilities
  ];
  const details = {
    ...venueDetails,
    workingTime: transformWorkingTime(venueDetails.workingTime),
    allowCatering: venueServices.catering.ownCatering
  };
  const features: string[] = [];
  Object.keys(get(venueDetails, 'features', [])).forEach(key => {
    if (venueDetails.features[key]) features.push(key);
  });
  const facilitiesData: any[] = allFacilities
    .filter((s: any) => s.selected)
    .map((s: any) => {
      const service: ServiceModel = new ServiceModel(s).buildSendData();
      return { ...service, is_enabled: true };
    });
  const cateringData: any[] = catering.cateringItems
    .filter((s: ant) => s.selected)
    .map((s: any) => {
      const service: any = new ServiceModel(s).buildSendData();
      return { ...service, is_enabled: true };
    });

  const { venue_id, venue_name }: { venue_id: string; venue_name: string } =
    await createVenueViaApi(new VenueDetailsForm(details).buildSendData());
  if (venue_id) {
    if (venueDetails.images.length) {
      await attachVenueImagesViaApi(
        { images_ids: venueDetails.images, venue_name },
        venue_id
      );
    }
    if (features.length) {
      await attachVenueFeatures({
        feature_ids: features,
        venue_id
      });
    }
    if (facilitiesData.length || cateringData.length) {
      await attachVenueServices({
        venue_services: [...facilitiesData, ...cateringData],
        venue_id
      });
    }
  }
  return { venue_id, venue_name };
};

const updateVenue = (_: any, payload: { form: any; id: any }): Promise<any> =>
  updateVenueViaApi(payload.form, payload.id);

const removeVenue = async (
  { commit }: { commit: any },
  id: string
): Promise<any> => {
  await removeVenueViaApi(id);
  commit('REMOVE_VENUE', id);
  return id;
};

const loadOrganisation = async (
  { commit, state }: { commit: any; state: any },
  throwUp: boolean
): Promise<any> => {
  // TODO: This causes the cache issue when switching among the vendors in the same browser
  // If re-logged in as another vendor you'd get the organisation form pre-filled with previous user data
  // if (state.organisation) return state.organisation;

  const organisation: any = await loadOrganisationViaApi(throwUp);
  const organisationDetailsModel: any = new OrganisationDetailsForm();
  organisationDetailsModel.loadFromAPI(organisation);
  commit('SET_ORGANISATION', organisationDetailsModel);
  return organisationDetailsModel;
};

const loadVenuesList = async ({ commit }: { commit: any }): Promise<any> => {
  const venues: any[] = await loadVenuesListViaApi();

  let venueModels: any[] = venues.map((venue: any) => {
    const model: any = new VenueDetailsForm();
    model.loadFromAPI(venue);
    return model;
  });

  venueModels = await Promise.all(
    venueModels.map(async (el: any): any => ({
      ...el,
      images: await loadVenueImage(el.id)
      // TODO: uncomment when venue list will be fixed!
      // spaces: await loadSpacesList(el.id),
    }))
  );
  commit('SET_VENUES_LIST', venueModels);
  return venueModels;
};

const loadVenue = async (
  { commit }: { commit: any },
  id: string
): Promise<any> => {
  const venue = await loadVenueViaApi(id);
  const model: any = new VenueDetailsForm();
  model.loadFromAPI(venue);
  // Resolve images
  model.images = await loadVenueImage(venue.venue_id);
  commit('SET_VENUE', model);
  return model;
};

const loadVenueFeatures = async ({
  commit
}: {
  commit: Function;
}): Promise<any> => {
  const features = await loadVenueFeaturesViaApi();
  const data = features.map(f => ({
    ...f,
    ...{ icon_name: FEATURES_ICONS[f.feature_name] }
  }));
  commit('SET_VENUE_FEATURES', data);
  return data;
};

const loadVenueServices = async ({ commit }: { commit: any }): Promise<any> => {
  const catering: any[] = [];
  const facilities: any = {
    presentFacilities: [],
    onDemandFacilities: []
  };
  const services = await loadVenueServicesViaApi();

  services.forEach(service => {
    const model: any = new ServiceModel();
    model.loadFromAPI(service);
    if (service.system_service_type === 'CATERING') {
      catering.push(model);
    } else if (service.system_service_type === 'FACILITY') {
      if (service.is_always_on_demand) {
        facilities.onDemandFacilities.push(model);
      } else {
        facilities.presentFacilities.push(model);
      }
    }
  });
  commit('SET_VENUE_FACILITIES', facilities);
  commit('SET_VENUE_CATERING', { cateringItems: catering });
  return services;
};

/**
 * Loading venue data from the localStorage
 * and save wizard step for the "Create venue" redirect button
 */
const loadFromStorage = ({ commit }: { commit: Function }): void => {
  const details: Nullable<string> = LocalDB.instance().getItem(
    LocalDB.FIELDS.VENUE_DETAILS
  );
  const facilities: Nullable<string> = LocalDB.instance().getItem(
    LocalDB.FIELDS.VENUE_SERVICES.facilities
  );
  const catering: Nullable<string> = LocalDB.instance().getItem(
    LocalDB.FIELDS.VENUE_SERVICES.catering
  );
  const tags: Nullable<string> = LocalDB.instance().getItem(
    LocalDB.FIELDS.VENUE_TAGS
  );
  const venueId = computed(() => globalThis.$store.getters['$_vendor/venueId']);

  if (!venueId.value) {
    if (details) {
      commit('SET_VENUE_DETAILS', JSON.parse(details));
      commit('SET_VENUE_WIZARD', 'FACILITIES');
    }
    if (facilities) {
      commit('SET_VENUE_SERVICES', {
        model: 'facilities',
        data: JSON.parse(facilities)
      });
      commit('SET_VENUE_WIZARD', 'CATERING');
    }
    if (catering) {
      commit('SET_VENUE_SERVICES', {
        model: 'catering',
        data: JSON.parse(catering)
      });
      commit('SET_VENUE_WIZARD', 'TAGS');
    }

    commit('SET_VENUE_TAGS', JSON.parse(tags) || []);
    commit('SET_VENUE_WIZARD', 'TAGS');
  }
};

const attachVenueImages = (
  _: any,
  payload: { data: any; id: any }
): Promise<any> => attachVenueImagesViaApi(payload.data, payload.id);
// END OF VENUE BLOCK

// 3. SPACE BLOCK
const loadSpaceFromStorage = ({ commit }: { commit: Function }): void => {
  const db: any = LocalDB.instance();
  const spaceSteps: string[] = [
    'DETAILS',
    'CONFIGURATIONS',
    'BOOKING_RULES',
    'FACILITIES',
    'PRICING',
    'FEATURES'
  ];
  spaceSteps.forEach((step: string, index: number): void => {
    const res: Nullable<string> = db.getItem(LocalDB.FIELDS[`SPACE_${step}`]);
    if (res) {
      commit(`SET_SPACE_${step}`, JSON.parse(res));
      commit('SET_SPACE_WIZARD', spaceSteps[index + 1]);
    }
  });
  const res: Nullable<string> = db.getItem(LocalDB.FIELDS.VENUE_ID);
  if (res) commit('SET_VENUE_ID', JSON.parse(res));
};

const loadSpaceStaticFeatures = async ({
  commit
}: {
  commit: any;
}): Promise<any> => {
  const data: any = await loadSpaceFeatures();
  commit('SET_SPACE_STATIC_FEATURES', data);
  return data;
};

const loadSpaceStaticCategories = async ({
  commit
}: {
  commit: any;
}): Promise<any> => {
  const data = await loadSpaceCategories();
  commit('SET_SPACE_STATIC_CATEGORIES', data);
  return data;
};

const loadSpaceStaticConfigurations = async ({
  commit
}: {
  commit: any;
}): Promise<any> => {
  const data: any = await loadSpaceConfigurations();
  commit('SET_SPACE_STATIC_CONFIGURATIONS', data);
  return data;
};

const loadSpaceServices = async (
    { commit }: { commit: any },
    params: { _: any; spaceId: any }
): any => {
  const { _, spaceId } = params;
  // TODO: Double check this part!
  const data: { facilities: any[] } = {
    facilities: []
  };
  const db: any = LocalDB.instance();

  let spaceServices: any[] = [];
  if (spaceId) spaceServices = await loadSpaceServicesViaApi(spaceId);

  const services: any[] = spaceServices.map((el: any) => ({
    ...el,
    is_enabled: true
  }));
  const staticServices = await loadSpaceStaticServices();
  const serviceList: any[] = [];
  staticServices.forEach((s: any): void => {
    const inSpace = services.find(
      (e: any): boolean => e.system_service_id === s.system_service_id
    );
    serviceList.push(inSpace || s);
  });

  serviceList.forEach((service: any): void => {
    const model: any = new ServiceModel();
    model.loadFromAPI(service);
    model.selected = service.is_venue
      ? service.is_venue
      : service.is_enabled || false;
    model.selectedLimitOption = service.is_inventory_enabled ? 1 : 0;
    data.facilities.push(model);
  });
  // Main getter for facilities
  const facilities = JSON.parse(db.getItem(LocalDB.FIELDS.SPACE_FACILITIES));
  commit('SET_SPACE_SERVICES', spaceId ? data : facilities || data);
  return serviceList;
};

const createSpace = async ({ state }: { state: any }): Promise<any> => {
  const {
    spaceDetails,
    spaceConfigurations,
    spaceBookingRules,
    spaceFacilities,
    spacePricing
  } = state;

  const preparedSpace: any = {
    venue_id: Number(spaceDetails.venueId),
    internal_name: spaceDetails.name,
    space_description: spaceDetails.description,
    access_instructions: spaceDetails.accessInstructions,
    categories: spaceDetails.activities.map((el: Activity) => ({
      category_id: el.id,
      has_mandatory: spaceFacilities.mandatoryConfirm
    })),
    booking_limit: spaceBookingRules.bookingsNumber || 0,
    space_size: Number(spaceConfigurations.size),
    has_discount: !!spacePricing.has_discount,
    discount_percentage: spacePricing.discount_percentage || null,
    discount_description: String(spacePricing.discount_description),
    wifi_name: spaceFacilities.wifi,
    wifi_code: spaceFacilities.wifiPassword,
    space_booking_type: spaceBookingRules.selectedBookingTypeOption
      ? 'MANUAL'
      : 'DIRECT',
    cancellation_th: spaceBookingRules.cancellationTime,
    book_before_min_th: spaceBookingRules.availableTime,
    host_approval_th: spaceBookingRules.decisionTime,
    short_day_price: spacePricing.short_day_price
      ? spacePricing.short_day_price
      : spacePricing.half_day_price,
    half_day_price: spacePricing.half_day_price,
    day_price: spacePricing.day_price,
    full_day_price: spacePricing.full_day_price,
    service_break: spacePricing.service_break,
    is_afterpay_allowed: spaceBookingRules.selectedPaymentOption !== 1,
    is_payment_options_selectable: spaceBookingRules.selectedPaymentOption === 2
  };

  const { features } = spaceDetails;
  const { facilities } = spaceFacilities;

  const configurations: any[] = spaceConfigurations.configurations
    .filter((c: any) => c.checked)
    .map((c: any) => {
      return {
        configuration_id: c.configuration_id,
        is_default: !c.custom,
        configuration_price: c.price || 0,
        min_guests: 0,
        max_guests: c.attendees,
        configuration_type: c.configuration_type
      };
    });

  const chosenFacilities: any[] = facilities
    .filter((s: any) => s.selected)
    .map((s: any) => {
      const service: any = new ServiceModel(s).buildSendData();
      return { ...service, is_enabled: true };
    });

  const { space_id }: { space_id: number } = await createSpaceViaApi(
    preparedSpace
  );
  if (space_id) {
    if (spaceDetails.images.length) {
      await addSpaceImages({ images_ids: spaceDetails.images, space_name: preparedSpace.internal_name }, space_id);
    }
    if (configurations.length) {
      await addSpaceConfigurations(
        {
          configurations
        },
        space_id
      );
    }
    if (!isEmpty(features)) {
      await addSpaceFeatures({
        feature_ids: keys(pickBy(features)).map(Number),
        space_id
      });
    }
    if (chosenFacilities.length) {
      await addSpaceFacilities({
        venue_services: [...chosenFacilities],
        space_id
      });
    }
  }
  return space_id;
};

const attachSpaceImages = (
  _: any,
  payload: { data: any; id: any }
): Promise<any> => addSpaceImages(payload.data, payload.id);

const removeSpace = async (_: any, id: string): Promise<void> => {
  await removeSpaceViaApi(id);
};

// END OF SPACE BLOCK

export default {
  initVendor,
  initStaticSpaceData,
  saveOrganisation,
  loadOrganisation,
  createVenue,
  updateVenue,
  removeVenue,
  loadVenuesList,
  loadVenue,
  loadVenueFeatures,
  loadVenueServices,
  loadFromStorage,
  attachVenueImages,
  loadSpaceFromStorage,
  loadSpaceStaticFeatures,
  loadSpaceStaticConfigurations,
  loadSpaceStaticCategories,
  loadSpaceServices,
  createSpace,
  attachSpaceImages,
  removeSpace,
  initSpecificVenueDetails
};
