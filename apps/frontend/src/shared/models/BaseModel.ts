class BaseModel {
  apiAttributes(): Record<string, string> {
    return {};
  }

  loadFromAPI(payload: any): void {
    Object.keys(this.apiAttributes()).forEach((key: string): void => {
      if (payload[this.apiAttributes()[key]] != null) {
        this[key] = payload[this.apiAttributes()[key]];
      }
    });
  }

  attributes(): string[] {
    return Object.keys(this).filter(
      (attribute: string) =>
        attribute[0] !== '_' && attribute !== 'general_error'
    );
  }
}

export default BaseModel;
