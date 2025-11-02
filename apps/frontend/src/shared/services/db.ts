import { Undefined } from '@/typings/global';

interface ILocalDBFields {
  TOKEN: string;
  ACCESS_TOKEN: string;
  REFRESH_TOKEN: string;
  LOGGED_IN: string;
  VENUE_DETAILS: string;
  VENUE_SERVICES: {
    facilities: string;
    catering: string;
  };
  VENUE_TAGS: string;
  VENUE_ID: string;
  SPACE_DETAILS: string;
  SPACE_CONFIGURATIONS: string;
  SPACE_BOOKING_RULES: string;
  SPACE_FACILITIES: string;
  SPACE_PRICING: string;
}

class LocalDB {
  static FIELDS: ILocalDBFields = {
    TOKEN: 'token',
    ACCESS_TOKEN: 'access_token',
    REFRESH_TOKEN: 'refresh_token',
    LOGGED_IN: 'logged_in',
    VENUE_DETAILS: 'venue_details',
    VENUE_SERVICES: {
      facilities: 'venue_facilities',
      catering: 'venue_catering'
    },
    VENUE_TAGS: 'venue_tags',
    VENUE_ID: 'venue_id',
    SPACE_DETAILS: 'space_details',
    SPACE_CONFIGURATIONS: 'space_configurations',
    SPACE_BOOKING_RULES: 'space_booking_rules',
    SPACE_FACILITIES: 'space_facilities',
    SPACE_PRICING: 'space_pricing'
  };

  static instance() {
    return new LocalDB();
  }

  getItem(item: string): Undefined<string> {
    return localStorage.getItem(item);
  }

  setItem(item: string, data: any): void {
    localStorage.setItem(item, data);
  }

  removeItem(item: string): void {
    localStorage.removeItem(item);
  }

  setCookie(cname: string, cvalue: string): void {
    if (!process.browser) return;
    const d: Date = new Date();
    d.setTime(d.getTime() + 365 * 24 * 60 * 60 * 1000);
    const expires: string = `expires=${d.toUTCString()}`;
    document.cookie = `${cname}=${cvalue};${expires};path=/`;
  }

  getCookie(cname: string): string {
    if (!process.browser) return '';
    const name: string = `${cname}=`;
    const ca: string[] = document.cookie.split(';');
    for (let i: number = 0; i < ca.length; i += 1) {
      let c: string = ca[i];
      while (c.charAt(0) === ' ') {
        c = c.substring(1);
      }
      if (c.indexOf(name) === 0) {
        return c.substring(name.length, c.length);
      }
    }
    return '';
  }
}

export default LocalDB;
