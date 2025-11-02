import BaseForm from '@/shared/models/BaseForm';

class VenueFacilitiesModel extends BaseForm {
  id: string;
  mandatoryFacilities: any[];
  onDemandFacilities: any[];
  presentFacilities: any[];

  constructor() {
    super();
    this.id = '';
    this.mandatoryFacilities = [];
    this.presentFacilities = [];
    this.onDemandFacilities = [];
  }

  apiAttributes(): Record<string, string> {
    return {
      id: 'id',
      mandatoryFacilities: 'mandatory-facilities',
      presentFacilities: 'present-facilities'
    };
  }
}

export default VenueFacilitiesModel;
