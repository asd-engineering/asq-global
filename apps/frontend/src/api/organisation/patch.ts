import patch from '@/api/base/with-authorization/patch';

/**
 * Patch organisation.
 *
 * @param {object} options Options.
 *
 * @returns {Promise}
 */
export default function (options: any): Promise<any> {
  return patch('organisation/public/', options);
}
