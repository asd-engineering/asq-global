import { ChatMessageType } from '@/generated-types/graphql.types';
import { Nullable } from '@/typings/global';

export enum PRE_SAVE_ACTION_TYPES {
  BOOKING = 'booking',
  CHAT = 'chat',
  COUPON_CODE = 'couponCode',
  SPACE_ID = 'spaceId',
  SPACE_ACTIVATION = 'spaceActivation'
}

interface PreSaveObject {
  couponCode?: string;
  chatType?: Nullable<ChatMessageType>;
  spaceId: number;
  space?: any;
  summary?: any;
  type: PRE_SAVE_ACTION_TYPES;
  venue?: any;
}

export const preSaveAction = (obj: PreSaveObject): void => {
  localStorage.setItem('preSavedType', obj.type);
  if (obj.space) {
    localStorage.setItem('preSavedSpace', JSON.stringify(obj.space));
  }
  if (obj.summary) {
    localStorage.setItem('preSavedBookingSummary', JSON.stringify(obj.summary));
  }
  if (obj.chatType) {
    localStorage.setItem('preSavedChatType', obj.chatType);
  }
  if (obj.venue) {
    localStorage.setItem('preSavedVenue', JSON.stringify(obj.venue));
  }
  if (obj.couponCode) {
    localStorage.setItem('preSavedCouponCode', obj.couponCode);
  }
  if (obj.spaceId) {
    localStorage.setItem('preSavedSpaceId', JSON.stringify(obj.spaceId));
  }
};

export const resetPreSaveAction = (): void => {
  localStorage.removeItem('preSavedType');
  localStorage.removeItem('preSavedSpace');
  localStorage.removeItem('preSavedBookingSummary');
  localStorage.removeItem('preSavedChatType');
  localStorage.removeItem('preSavedVenue');
  localStorage.removeItem('preSavedCouponCode');
  localStorage.removeItem('preSavedSpaceId');
};
