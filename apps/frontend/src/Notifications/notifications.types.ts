import { EventNotification } from '@/generated-types/graphql.types';
import { RawLocation, Location } from 'vue-router';

export type ActionLink =
  | ((params?: EventNotification) => string | RawLocation | Location)
  | string;
