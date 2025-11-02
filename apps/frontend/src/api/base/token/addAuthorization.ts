import { getStorageToken } from '@/Authentication/utils/storage';
import { Nullable } from '@/typings/global';

/**
 * Add authorization header to options.
 * @param {object} options Request options.
 */
export default async function (options: object): Promise<any> {
  const opt = options || Object.create(null);
  opt.headers = opt.headers || Object.create(null);
  const token: Nullable<string> = await getStorageToken();
  if (token) {
    opt.headers.Authorization = `Bearer ${token}`;
  }
  return opt;
}
