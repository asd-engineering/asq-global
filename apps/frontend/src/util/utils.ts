import { isObject, isArray } from 'lodash';
import { enumDayOfWeek } from '@/util/dates';
import { Nullable } from '@/typings/global';
import {
  Maybe,
  WorkingTime,
  WorkingTimeListItem
} from '@/generated-types/graphql.types';

/**
 * Debounces a function to enhance performance for events like scrolling, resizing, etc.
 * The function limits the rate at which a function can fire.
 *
 * @param {Function} func - The original function that you want to debounce.
 * @param {number} wait - Time in milliseconds to delay the function execution after the last event.
 * @param {boolean} immediate - If true, triggers the function on the leading edge instead of the trailing edge.
 * @returns {Function} A debounced version of the original function.
 */
export const debounce = (
  func: Function,
  wait: number,
  immediate: boolean
): Function => {
  let timeout: NodeJS.Timeout;
  return function fn(...args: any[]): void {
    const context = this;
    clearTimeout(timeout);
    timeout = setTimeout(() => {
      timeout = null;
      if (!immediate) func.apply(context, args);
    }, wait);
    if (immediate && !timeout) func.apply(context, args);
  };
};

/**
 * Save current full path to local storage if it's not the homepage
 * User will be redirected to the saved URL after successful authentication action
 * @param {string} url - The current URL to be saved
 * @returns {void}
 */
export const saveCurrentPath = (url: string): void => {
  localStorage.setItem('loginRedirectUrl', url);
};

/**
 * Format time from minutes into string HH:mm
 * @param {number} minutes Number of minutes (1350)
 * @returns {string} Time string (22:30)
 */
export const reFormatTime = (minutes: number): string => {
  const hours: number = Math.floor(minutes / 60);
  const minutesLeft: number = minutes % 60;
  return `${hours < 10 ? `0${hours}` : hours}:${
    minutesLeft < 10 ? `0${minutesLeft}` : minutesLeft
  }`;
};

/**
 * Parses a JSON Web Token (JWT) and returns its payload as a JSON object.
 * JWTs are typically composed of three parts separated by dots (.): Header, Payload, and Signature.
 * This function extracts and decodes the Payload part of the JWT.
 *
 * @param {string} st - The JWT string to be parsed.
 * @returns {Object} The decoded payload of the JWT as a JSON object.
 */
export const parseJwt = (st: string): any => {
  const base64Url: string = st.split('.')[1];
  const base64: string = base64Url.replace(/-/g, '+').replace(/_/g, '/');
  const jsonPayload: string = decodeURIComponent(
    atob(base64)
      .split('')
      .map(function (c: string) {
        return '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2);
      })
      .join('')
  );

  return JSON.parse(jsonPayload);
};

/**
 * Get removed and added images for venues or spaces
 * @param {Array<Object>} oldArray Previous array of images
 * @param {Array<Object>} newArray New array of images
 * @returns {Object} Object with removed and added images
 */
export const checkRemovedAndNewImages = (
  oldArray: Array<Object>,
  newArray: Array<Object>
): { removedIds: Array<Object>; newIds: Array<Object> } => {
  const oldIds: Array<string> = oldArray.map(
    (image: Object) => image.image_id || image
  );
  const newItems: Array<string> = newArray.map(
    (image: Object) => image.image_id || image
  );
  const removedIds: Array<string> = oldIds.filter(
    (image: string) => !newItems.includes(image)
  );
  const newIds: Array<string> = newItems.filter(
    (image: string) => !oldIds.includes(image)
  );

  return { removedIds, newIds };
};

/**
 * Checking removed and added features for venues
 *
 * @param {Object} oldFeatures previous list of features
 * @param {Object} newFeatures new list of features
 *
 * @returns {Array, Array}
 */
export const checkRemovedAndNewFeatures = (
  oldFeatures: Record<string, boolean>,
  newFeatures: Record<string, boolean>
) => {
  const oldFeaturesIds: number[] = Object.keys(oldFeatures)
    .filter(id => oldFeatures[id])
    .map(id => parseInt(id, 10));
  const newFeaturesIds: number[] = Object.keys(newFeatures)
    .filter(id => newFeatures[id])
    .map(id => parseInt(id, 10));

  const removedIds: number[] = oldFeaturesIds.filter(
    id => !newFeaturesIds.includes(id)
  );
  const newIds: number[] = newFeaturesIds.filter(
    id => !oldFeaturesIds.includes(id)
  );

  return { removedIds, newIds };
};

/**
 * Converts a string from snake_case to camelCase.
 * This function specifically targets strings with underscores ('_') followed by a letter
 * and converts them to a camelCase format by removing the underscore and capitalizing the following letter.
 * It's typically used for converting object keys or variable names in programming contexts where camelCase
 * is the preferred notation, especially in JavaScript.
 *
 * @param {string} string - The snake_case string to be converted to camelCase.
 * @returns {string} The converted string in camelCase format.
 */
const toCamel = (string: string): string => {
  return string.replace(/(_\w)/g, function (m: string) {
    return m[1].toUpperCase();
  });
};

/**
 * Converts all object keys from snake_case to camelCase.
 * This function is recursive and will process all nested objects and arrays.
 * It assumes the presence of 'isObject' and 'isArray' utility functions to check types,
 * and a 'toCamel' function to convert individual string keys from snake_case to camelCase.
 *
 * @param {Object|Array} object - The object (or array) with keys in snake_case format.
 * @returns {Object|Array} A new object (or array) with all keys converted to camelCase format.
 */
export const snakeToCamel = (object: any): any => {
  if (isObject(object)) {
    const n: any = {};
    Object.keys(object).forEach((k: string): void => {
      n[toCamel(k)] = snakeToCamel(object[k]);
    });

    return n;
  } else if (isArray(object)) {
    return object.map((i: any) => {
      return snakeToCamel(i);
    });
  }
  return object;
};

/**
 * Checking added, changed and removed services for venues or spaces
 *
 * @param {Array} oldServices previous array of services
 * @param {Array} newServices changed array of services
 *
 * @returns {Array, Array, Array}
 */
export const servicesInOperationOrder = (
  oldServices: Array<any>,
  newServices: Array<any>
): {
  addedServices: Array<any>;
  changedServices: Array<any>;
  removedIds: Array<any>;
} => {
  const oldIds: Array<number> = oldServices.map(
    (service: any) => service.system_service_id
  );
  const newIds: Array<number> = newServices.map(
    (service: any) => service.system_service_id
  );

  const addedServices: Array<any> = newServices.filter(
    (service: any) => !oldIds.includes(service.system_service_id)
  );
  addedServices.forEach((service: any) => delete service.venue_service_id);

  const addedIds: Array<number> = addedServices.map(
    (service: any) => service.system_service_id
  );
  const changedServices: Array<any> = newServices.filter(
    (service: any) => !addedIds.includes(service.system_service_id)
  );

  const removedIds: Array<number> = oldServices
    .filter((service: any) => !newIds.includes(service.system_service_id))
    .map((service: any) => service.venue_service_id);

  return { addedServices, changedServices, removedIds };
};

/**
 * Format time from string HH:mm into number of minutes
 * @param {string} time Time string (22:30)
 * @returns {number} Time in minutes (1350)
 */
const formatTime = (time: string): number => {
  const [hours, minutes] = time.split(':');
  return parseInt(hours, 10) * 60 + parseInt(minutes, 10);
};

/**
 * Transform working time object into array of day slots
 *
 * @param {object} obj workingTime object
 *
 * @returns {Array}
 */
export const transformWorkingTime = (obj: object): Array<object> => {
  const working: Array<object> = [];
  Object.values(obj).forEach((e: Array<object>, i: number): void => {
    if (e.length) {
      const open_time: string = formatTime(e[0].open);
      const close_time: string =
        e[0].close === '00:00' ? 1440 : formatTime(e[0].close);
      working.push({
        week_day: i + 1,
        open_time,
        close_time
      });
    }
  });
  return working;
};

/**
 * Generates a GUID (Globally Unique Identifier), commonly used as a unique identifier in software applications.
 * The GUID is a 128-bit number, typically represented as a 32-character hexadecimal string, formatted in 5 groups
 * separated by hyphens, in the form 8-4-4-4-12.
 * This implementation uses random numbers to generate each part of the GUID, ensuring uniqueness with a high probability.
 *
 * @returns {string} A string representation of the GUID.
 */
export const generateGuid = (): string => {
  let result: string;
  let i: string;
  let j: number;
  result = '';
  for (j = 0; j < 32; j += 1) {
    if (j === 8 || j === 12 || j === 16 || j === 20) result = `${result}-`;
    i = Math.floor(Math.random() * 16)
      .toString(16)
      .toUpperCase();
    result += i;
  }
  return result;
};

/**
 * Generate working time object from array of day slots
 *
 * @param {array} arr workingTime array
 * @param {any} wt - An object representing the template structure for working time.
 *
 * @returns {Object}
 */
export const generateWorkingTime = (arr: any[], wt: any): any => {
  // Check if we are using object from local storage
  if (!Array.isArray(arr)) return { ...arr };

  Object.values(wt).forEach((e: any[], i: number): void => {
    const isInArray = arr.find((s: any): boolean => s.week_day === i + 1);
    if (isInArray) {
      e.push({
        open: reFormatTime(isInArray.open_time),
        close: reFormatTime(isInArray.close_time)
      });
    }
  });
  return wt;
};

/**
 * Get item from local storage
 * @param {string} key Key to search for (e.g. 'loginRedirectUrl')
 * @returns {any} Stored item (e.g. '/en/venue/1')
 */
export const getItemLocalStorage = (key: string): any => {
  const json: Nullable<string> = localStorage.getItem(key);
  if (!json) return null;

  return JSON.parse(json);
};

/**
 * Adds tax to price
 * @param {number} price Price value (without tax, 50.00)
 * @param {number} percent Tax value (5)
 * @return {string} Price with tax as a string (55.00)
 */
export const calculatePriceWithTax = (
  price: number,
  percent: number
): string => {
  const tax: number = (price * percent) / 100;
  return (price + tax).toFixed(2);
};

/**
 * Adds tax and VAT to price
 * @param {number} price Price value (without tax, 50.00)
 * @param {number} percent Tax value (5)
 * @param {number} vat VAT value (10)
 * @return {string} Price with tax and  VAT as a string (65.00)
 */
export const calculatePriceWithTaxAndVAT = (
  price: number,
  percent: number,
  vat: number
): string => {
  const priceWithTax: number = price + (price * percent) / 100;
  const vatAmount: number = (priceWithTax * vat) / 100;
  return (priceWithTax + vatAmount).toFixed(2);
};

/**
 * Format working time object from array of day slots
 *
 * @param {array} venueOpeningHours workingTime array
 *
 * @returns {Object}
 */
export const formatVenueOpeningHours = (
  venueOpeningHours:
    | Array<Maybe<WorkingTime>>
    | Array<Maybe<WorkingTimeListItem>>
    | undefined
): { [key: string]: string } | undefined => {
  if (!venueOpeningHours) return;

  const isLegacy: boolean =
    !!venueOpeningHours[0] && venueOpeningHours[0]['openTime'] !== undefined;
  const formattedVenueOpeningHours: { [key: string]: string } = {};
  let formattedWorkingTime: WorkingTime[];
  if (isLegacy) {
    const filteredNonNullWorkingTime = (
      venueOpeningHours as Maybe<WorkingTimeListItem>[]
    ).filter(
      (time: Maybe<WorkingTimeListItem>) =>
        time &&
        typeof time.weekDay === 'number' &&
        typeof time.openTime === 'number' &&
        typeof time.closeTime === 'number'
    );
    formattedWorkingTime = (
      filteredNonNullWorkingTime as WorkingTimeListItem[]
    ).map((time: WorkingTimeListItem) => ({
      week_day: time.weekDay as number,
      open_time: time.openTime as number,
      close_time: time.closeTime as number
    }));
  } else {
    formattedWorkingTime = (venueOpeningHours as Maybe<WorkingTime>[]).filter(
      (time: Maybe<WorkingTime>) => !!time
    );
  }

  formattedWorkingTime.forEach((time: WorkingTime): void => {
    const dayOfWeekName: string =
      enumDayOfWeek.get(time.week_day) || enumDayOfWeek[1];
    formattedVenueOpeningHours[dayOfWeekName] = `${reFormatTime(
      time.open_time
    )} - ${reFormatTime(time.close_time)}`;
  });

  return formattedVenueOpeningHours;
};

/**
 * Validates an email address using a regular expression.
 * This function checks if the provided email address conforms to a standard format.
 * The regular expression used in this function is designed to match most common email formats, including
 * those with domain names and subdomains. It checks for general patterns found in email addresses like
 * segments separated by '@', domain parts with periods, and character restrictions before and after the '@' symbol.
 * Note: This regex does not cover some less common email address formats but works well for general use cases.
 *
 * @param {string} email - The email address to be validated.
 * @returns {boolean} True if the email address is valid according to the regex pattern, false otherwise.
 */
export const validateEmail = (email: string): boolean => {
  const re: RegExp =
    /^(([^<>()[\]\\.,;:\s@"]+(\.[^<>()[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,}))$/;
  return re.test(String(email).toLowerCase());
};

/**
 * Validates a phone number using a regular expression.
 * This function checks if the provided phone number conforms to a specific format.
 * The regular expression used here is designed to match phone numbers that start with a plus sign ('+')
 * followed by digits. This format is commonly used for international phone numbers.
 * It's important to note that this regex pattern is quite basic and might not cover all valid phone number formats.
 * More complex patterns might be required to validate phone numbers from specific countries or regions.
 *
 * @param {string} phone - The phone number to be validated.
 * @returns {boolean} True if the phone number is valid according to the regex pattern, false otherwise.
 */
export const validatePhone = (phone: string): boolean => {
  const re: RegExp = /^[+]\d+$/;
  return re.test(String(phone).toLowerCase());
};
