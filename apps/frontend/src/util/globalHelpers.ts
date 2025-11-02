import { lnManager } from '@/i18n/lnManager';

export const useGetLocalizedPath = (path: string): string => {
  return lnManager.storageLanguage !== 'undefined' &&
    globalThis.$i18n.locale !== 'nl'
    ? `/${globalThis.$i18n.locale}/${path}`
    : `/${path}`;
};

export const useGetStyles = (data: any): any => {
  return data.style && data.style.length ? JSON.parse(data.style) : null;
};

export const optimizeImage = (url: string): string => {
  const connectionSpeedType = navigator?.connection?.effectiveType;
  if (connectionSpeedType === '2g' || connectionSpeedType === '3g') {
    return `${url},q-50`;
  }
  return url;
};

export const visibilityChanged = (
  isVisible: boolean,
  entry: IntersectionObserver
): void => {
  if (isVisible) {
    setTimeout((): void => {
      const image = entry.target;
      image.src = image.dataset.src;
    }, 10);
  }
};

export const backgroundVisibilityChanged = (
  isVisible: boolean,
  entry: IntersectionObserver
): void => {
  if (isVisible) {
    setTimeout((): void => {
      const image = entry.target;
      image.classList.remove('lazy');
    }, 10);
  }
};

export const cleanObjectKeys = <T extends { [key: string]: any }>(
  obj: T
): T => {
  // Iterate over each key in the object
  Object.keys(obj).forEach((key: string): void => {
    const value: any = obj[key];
    // Check if the value is undefined
    if (value === undefined) {
      // Remove the key from the object
      delete obj[key];
    } else if (Array.isArray(value)) {
      // Check if the value is an empty array
      if (value.length === 0) {
        // Remove the key from the object
        delete obj[key];
      }
    }
  });
  return obj;
};
