/**
 * Add default predefined options to request.
 * @param {object} options Reqeust options.
 */
export default function (options: object): object {
  return {
    mode: 'cors',
    credentials: 'same-origin',
    redirect: 'follow',
    referrer: 'no-referrer',
    headers: {
      'Content-Type': 'application/json'
    },
    ...options
  };
}
