import APIClient from '@/shared/services/api';

export const addSpaceConfigurations = (
  data: any,
  id: string | number
): Promise<any> =>
  APIClient.postData(
    `space/${id}/configuration/bulk/`,
    data,
    true,
    false,
    true
  );

export const addSpaceFacilities = (data: any): Promise<any> =>
  APIClient.postData('space/facility/bulk/', data, true, false, true);

export const addSpaceFeatures = (data: any): Promise<any> =>
  APIClient.postData('space/feature/bulk/', data, true);

export const addSpaceImages = (data: any, id: string | number): Promise<any> =>
  APIClient.postData(`image/space/${id}/bulk/`, data, true);

export const attachVenueFeatures = (data: any): Promise<any> =>
  APIClient.postData('venue/feature/bulk/', data, true, false, true);

export const attachVenueImages = (data: any, id: string): Promise<any> =>
  APIClient.postData(`image/venue/${id}/bulk/`, data, true);

export const attachVenueServices = (data: any): Promise<any> =>
  APIClient.postData('venue/services/bulk/', data, true);

export const createSpace = (form: any): Promise<any> =>
  APIClient.postData('space/', form, true, false, true);

export const createVenue = (form: any): Promise<any> =>
  APIClient.postData('venue/', form, true, false, true);

export const loadOrganisation = (throwUp: boolean): Promise<any> =>
  APIClient.getData('organisation/', true, throwUp);

export const loadSpaceCategories = (): Promise<any> =>
  APIClient.getData('category/', true, false);

export const loadSpaceConfigurations = (): Promise<any> =>
  APIClient.getData('configuration/', true, false);

export const loadSpaceFeatures = (): Promise<any> =>
  APIClient.getData('feature/space/', true, false);

export const loadSpaceImages = (spaceId: string | number): Promise<any> =>
  APIClient.getData(`image/space/${spaceId}/`, true, false);

export const loadSpaceServices = (venueId: string | number): Promise<any> =>
  APIClient.getData(`space/${venueId}/facility/`, true, false);

export const loadSpaceStaticServices = (): Promise<any> =>
  APIClient.getData('service/space/', true, false);

// export const loadSpacesList = (venueId: string | number): Promise<any> =>
//   APIClient.getData(`venue/${venueId}/space/`, true, false);

export const loadVenue = (id: string | number): Promise<any> =>
  APIClient.getData(`venue/${id}/`, true, false);

export const loadVenueFeatures = (): Promise<any> =>
  APIClient.getData('feature/venue/', true, false);

export const loadVenueImage = (id: string | number): Promise<any> =>
  APIClient.getData(`image/venue/${id}/`, true, false);

export const loadVenueServices = (): Promise<any> =>
  APIClient.getData('service/venue/', true, false);

// export const loadVenueServicesById = (venueId: string | number): Promise<any> =>
//   APIClient.getData(`venue/${venueId}/services/`, true, false);

export const loadVenuesList = (): Promise<any> =>
  APIClient.getData('venue/', true, false);

export const removeSpace = (id: string | number): Promise<void> =>
  APIClient.deleteData(`space/${id}/`, true, false);

export const removeVenue = (id: string): Promise<void> =>
  APIClient.deleteData(`venue/${id}/`, true, false);

const getPreparedForm = (form: any, dic: [string, string][]): any => {
  const preparedForm: any = dic.reduce((acc: any, curr: [string, string]) => {
    const [key1, key2] = curr;
    return {
      ...acc,
      [key2]: form[key1]
    };
  }, Object.create(null));
  preparedForm.is_finance_coc_geo = true;
  return preparedForm;
};

export const saveOrganisation = (form: any): Promise<any> => {
  if (form.organisation_type.toUpperCase() === 'PUBLIC') {
    return APIClient.postData(
      'organisation/public/',
      { ...form, is_finance_coc_geo: true },
      true
    );
  }
  return APIClient.postData(
    'organisation/private/',
    getPreparedForm(form, [
      ['finance_email', 'finance_email'],
      ['name', 'organisation_name'],
      ['place_id', 'place_id'],
      ['finance_place_id', 'finance_place_id'],
      ['vat_number', 'vat_number'],
      ['vat_rate', 'vat_rate']
    ]),
    true
  );
};

export const searchAddressByCoC = (coc: string): Promise<any> =>
  APIClient.getData(`kvk/get_address/${coc}/`);

export const updateVenue = (form: any, id: string): Promise<any> =>
  APIClient.patchData(`venue/${id}`, form, true, false, true);
