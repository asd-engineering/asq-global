import addBaseURL from '@/api/base/addBaseURL';
import addDefaultOptions from '@/api/base/addDefaultOptions';
import { getStorageToken } from '@/Authentication/utils/storage';
import { refreshAuthToken } from '@/Authentication/utils/token';
import { Nullable } from '@/typings/global';

/**
 * Make a request.
 * @param {string} url Route path.
 * @param {object} options Request options.
 */
export default async function (
  url: string,
  options: object
): Promise<Response> {
  const request: Request = new Request(addBaseURL(url));
  const response: Response = await fetch(request, addDefaultOptions(options));
  if (response.status === 401 && process.browser) {
    let tokens;

    const storeToken: Nullable<string> = getStorageToken();
    if (!storeToken) {
      try {
        tokens = await refreshAuthToken();
      } catch (error) {
        if (error) {
          throw error;
        }
      }
    }
    if (tokens || storeToken) {
      options.headers.Authorization = tokens.accessToken ?? storeToken;
      return await fetch(request, addDefaultOptions(options));
    }
  }
  return response;
}
