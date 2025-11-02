import { DataTableSettings } from '@/Services/services.types';

export enum ServicesRoutes {
  SERVICES = 'services'
}

export const DATA_TABLE_SETTINGS: DataTableSettings = {
  datatableCSS: {
    table: 'table table-hover table-center',
    theadTh: 'header-item',
    thWrapper: 'th-wrapper',
    arrowsWrapper: 'arrows-wrapper',
    arrowUp: 'arrow up',
    arrowDown: 'arrow down',
    footer: 'footer'
  },
  isLoading: false,
  sort: 'asc',
  sortField: 'status'
};
