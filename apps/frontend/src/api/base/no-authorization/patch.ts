import request from '@/api/base/request';

/**
 * Make a PATH request.
 *
 * @param {string} url Route path.
 * @param {object} options Request options.
 *
 * @returns {Promise}
 */
export default function (url: string, options: object = {}) {
  return request(url, {
    ...options,
    method: 'PATCH'
  });
}
