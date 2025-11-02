import get from '@/api/base/with-authorization/get';

/**
 * Fetch a list of space configurations.
 *
 * @param {number} id Space ID.
 *
 * @returns {Promise}
 */
export default function (id: number): Promise<any> {
  return get(`space/${id}/configuration/`);
}
