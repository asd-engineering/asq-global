import { validateEmail, validatePhone } from '@/util/utils';

class ValidationHelper {
  static phone(form: any, value: string): boolean {
    return value ? validatePhone(value) : true;
  }

  static email(form: any, value: string): boolean {
    return value ? validateEmail(value) : true;
  }

  static required(form: any, value: any): any {
    return value;
  }

  static requiredIfEqual(form: any, value: any, validationRule: any): boolean {
    return form[validationRule.field] === validationRule.value ? value : true;
  }

  static maxLength(form: any, value: string, validationRule: any): boolean {
    return value.length <= validationRule.value;
  }

  static minLength(form: any, value: string, validationRule: any): boolean {
    return value.length >= validationRule.value;
  }

  static maxInt(form: any, value: number, validationRule: any): boolean {
    return value <= validationRule.value;
  }

  static oneOfValues(form: any, value: any, validationRule: any): boolean {
    return validationRule.values.includes(value);
  }
}

export default ValidationHelper;
