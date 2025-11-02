import APIClient from '@/shared/services/api';

export const findVenues = (params: any) =>
  APIClient.postData('venue/find/', params, false);

export const getAllCategories = (): Promise<any> =>
  APIClient.getData('category/');

export const getImageById = (id: string): Promise<any> =>
  APIClient.getData(`image/${id}/`, true, false);

export const loadImage = async (
  id: string,
  width: number,
  height: number
): Promise<object> => {
  const images: any = await APIClient.postData(
    'images/get_image/',
    {
      ids: [id],
      width,
      height
    },
    false,
    false
  );
  return images.images.length ? images.images[0] : {};
};

export const loadModelImages = (model: string, id: string): Promise<any> =>
  APIClient.getData(`image/${model}/${id}/`, true, false);

export const removeAvatar = (accountId: string): Promise<any> =>
  APIClient.deleteData(`image/account/${accountId}/`, true, false);

export const removeOrgLogo = (orgId: string): Promise<any> =>
  APIClient.deleteData(`image/organisation/${orgId}/`, true, false);

export const uploadImage = (form: any): Promise<any> =>
  APIClient.postData('image/', form, true, false, true);

// const validatePhone = (params: any): Promise<any> =>
//   APIClient.postData('phone/validate/', params, false);
