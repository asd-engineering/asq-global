import { UserRoleState } from '@/generated-types/graphql.types';
import { Undefined } from '@/typings/global';

export type feedbackFormType = {
  feedbackId?: number;
  userName: string;
  companyName: string;
  jobTitle: string;
  userRole: UserRoleState;
  feedbackText: string;
};

export type DataTableType = {
  cityId: Undefined<number>;
  cityName: Undefined<string>;
  cityCounter: Undefined<number>;
  cityUrl: Undefined<string>;
  regionName: Undefined<string>;
};
