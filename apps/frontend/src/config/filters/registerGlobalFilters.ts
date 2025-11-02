import Vue from 'vue';

import {
  currencyFilter,
  momentFilter,
  truncateText
} from '@/util/templateFilters';

type globalFilter = {
  id: string;
  filter: any;
};

const globalFilters: globalFilter[] = [
  { id: 'currency', filter: currencyFilter },
  { id: 'moment', filter: momentFilter },
  { id: 'truncate', filter: truncateText }
];

/**
 * Register Vue global template filters from the globalFilters array
 */
export const registerGlobalFilters = (): void => {
  globalFilters.forEach((filter: globalFilter) => {
    Vue.filter(filter.id, filter.filter);
  });
};
