import get from '@/api/base/with-authorization/get';

/**
 * Fetch a list of venue services.
 *
 * @param {number} venueID Venue ID.
 *
 * @returns {Promise}
 */
export default function (venueID: number): Promise<any> {
  return get(`venue/${venueID}/services/`);
}
