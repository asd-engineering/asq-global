import BaseForm from '@/shared/models/BaseForm';

class SpaceConfigurationsModel extends BaseForm {
  configurations: any[];
  id: string;
  size: string;

  constructor() {
    super();
    this.id = '';
    this.size = '';
    this.configurations = [];
  }
}

export default SpaceConfigurationsModel;
