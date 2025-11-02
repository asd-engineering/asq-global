import APIClient from '@/shared/services/api';

const register = (form: any): Promise<any> =>
  APIClient.postData('account/registration/', form, false);

const login = (form: any): Promise<any> =>
  APIClient.postData('account/auth-token/', form, false);

const accessToken = (token: string): Promise<any> =>
  APIClient.getData(`account/access-token/${token}/`, false);

const userInfo = (): Promise<any> => APIClient.getData('account/');

const facebook = (token: string): Promise<any> =>
  APIClient.postData('account/oauth/facebook/', { token }, false);

const google = (token: string): Promise<any> =>
  APIClient.postData('account/oauth/google/', { token }, false);

const linkedin = (token: string): Promise<any> =>
  APIClient.postData('account/oauth/linkedin/', { token }, false);

const resendVerification = (method: string): Promise<any> =>
  APIClient.postData('account/resend-verification/', { method }, true);

const verifyEmail = (token: string): Promise<any> =>
  APIClient.getData(`account/verify-email/${token}/`, false);

const verifyPhone = (code: string | number): Promise<any> =>
  APIClient.getData(`account/verify-phone/${code}/`, false);

const updateProfile = (
  data: any,
  disableConfirmation: boolean = false
): Promise<any> => {
  const url: string = disableConfirmation
    ? 'account/profile/?registration=true'
    : 'account/';
  return APIClient.patchData(url, data, true);
};

export default {
  register,
  login,
  accessToken,
  userInfo,
  facebook,
  google,
  linkedin,
  verifyEmail,
  verifyPhone,
  updateProfile,
  resendVerification
};
