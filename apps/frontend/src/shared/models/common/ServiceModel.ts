import BaseForm from '@/shared/models/BaseForm';
import { Nullable } from '@/typings/global';

class ServiceModel extends BaseForm {
  description: string;
  enabled: boolean;
  expectQuantity: boolean;
  fields: any;
  icon: string;
  id: Nullable<number>;
  inventory: any;
  inventoryAllowed: boolean;
  inventoryEnabled: boolean;
  label: string;
  maxInventory: number;
  onDemand: boolean;
  orderType: string;
  price: any;
  selectable: boolean;
  selected: boolean;
  selectedLimitOption: number;
  vat: any;
  venueServiceId: Nullable<number>;
  venueServiceOrderType: string;

  constructor(props: any) {
    super(props);
    this.id = null;
    this.venueServiceId = null;
    this.label = '';
    this.icon = 'wifi';
    this.selected = false;
    this.selectable = true;
    this.price = null;
    this.fields = null;
    this.vat = null;
    this.description = '';
    this.inventory = null;
    this.inventoryEnabled = false;
    this.enabled = false;
    this.onDemand = false;
    this.expectQuantity = false;
    this.maxInventory = 0;
    this.orderType = 'STATIC';
    this.venueServiceOrderType = 'STATIC';
    this.inventoryAllowed = false;
    this.selectedLimitOption = 0;

    if (props)
      Object.keys(props).forEach((k: string): void => {
        this[k] = props[k];
      });
  }

  apiAttributes(): Record<string, string> {
    return {
      id: 'system_service_id',
      venueServiceId: 'venue_service_id',
      label: 'system_service_name',
      description: 'description',
      enabled: 'is_enabled',
      inventoryEnabled: 'is_inventory_enabled',
      onDemand: 'is_on_demand',
      maxInventory: 'max_inventory',
      vat: 'vat_rate',
      price: 'price',
      selected: 'is_enabled',
      orderType: 'order_type',
      venueServiceOrderType: 'venue_service_order_type',
      inventoryAllowed: 'is_inventory_allowed',
      expectQuantity: 'expect_quantity',
      allowOnDemand: 'allow_on_demand'
    };
  }
}

export default ServiceModel;
