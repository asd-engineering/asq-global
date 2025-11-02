import { InventoryService } from '@/generated-types/graphql.types';
import { Translation } from '@/typings/general';

export interface IServiceTableRow extends InventoryService {
  venue_id: number;
  service_id: number;
  spaces_count: number;
  status: string;
}

interface DataTableCSS {
  table: string;
  theadTh: string;
  thWrapper: string;
  arrowsWrapper: string;
  arrowUp: string;
  arrowDown: string;
  footer: string;
}

export interface DataTableSettings {
  datatableCSS: DataTableCSS;
  isLoading: boolean;
  sort: string;
  sortField: string;
}

export type TableLabel = {
  name: string;
  label: Translation;
  sortable: boolean;
  customElement: string;
};
