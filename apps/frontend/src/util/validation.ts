import { Validation } from 'vuelidate';
import i18n from '@/i18n/i18n-setup';
import { GQLError, ServerErrors } from '@/util/graphql';
import Vue from 'vue';
import { reactive } from '@vue/composition-api';

type validationError = {
  [x: string]: string | { key: string; message: string };
};

type ValidationResult<K = any> = {
  fields: {
    [P in keyof K]: string | ServerErrors.Error;
  };
  general: string | ServerErrors.Error;
};

export const server = (property: string) => {
  return function () {
    return this.serverValidate(property);
  };
};

export const serverValidationMixin = {
  data() {
    return {
      serverErrors: {}
    };
  },
  methods: {
    async serverValidate(key: string) {
      return !this.serverErrors[key];
    }
  }
};

export const validationRules: { [k: string]: any } = {
  alphabetAndDashOnlyValidator: i18n.t('common.errors.invalid_user_name'),
  IBAN: i18n.t('common.errors.iban_invalid'),
  required: i18n.t('common.errors.required'),
  checked: i18n.t('common.errors.required'),
  requiredIf: i18n.t('common.errors.required'),
  email: i18n.t('common.errors.email_invalid'),
  same: i18n.t('common.errors.same')
};

export const prefixError = (name: string, error: GQLError.Error) => {
  return {
    ...error,
    entity: error?.entity?.replace(new RegExp(`(^${name}$)`, 'g'), '_$1')
  };
};

const isGQLError = (error: any): error is { graphQLErrors: GQLError.Error[] } =>
  error && 'graphQLErrors' in error;

const getValidationError = (
  error: string | { key: string; message: string }
) => {
  if (typeof error === 'object' && 'key' in error) {
    return i18n.t(`common.errors.${error.key}`) as string;
  }
  return error;
};

export const getErrors = (form: Validation, validation: validationError) => {
  const regExp = new RegExp(/^\$/);
  return Object.entries(form)
    .filter(([key]) => !regExp.test(key))
    .reduce(
      (res, [key, field]) => ({
        ...res,
        [key]: Object.entries(validation).reduce((error, [rule, value]) => {
          if (key === 'phone') {
            if (field.formatted_number[rule] === false) {
              return getValidationError(value);
            }
          }
          if ((key === rule && field === false) || field?.[rule] === false) {
            if (typeof value === 'object' && 'key' in value) {
              return i18n.t(`common.errors.${value.key}`) as string;
            }
            return value;
          }
          return error;
        }, '')
      }),
      {}
    );
};

const notValid = (errors: object[] | object) => {
  return Object.values(errors).some(item =>
    typeof item === 'object' ? notValid(item) : Boolean(item)
  );
};

export const isValid = (
  form: Validation,
  gqlError?: { graphQLErrors: GQLError.Error[] } | GQLError.Error
) => {
  const error = ServerErrors.extractGQLError(
    isGQLError(gqlError) ? gqlError.graphQLErrors : gqlError
  );
  const errors = Object.assign(
    {},
    getErrors(form, { ...error, ...validationRules }),
    form.$each?.$iter &&
      Object.values(form.$each.$iter).map((item: any) =>
        getErrors(item, { ...validationRules, ...error })
      )
  );

  return !notValid(errors);
};

export const validateForm = (
  form: Validation,
  gqlError?: { graphQLErrors: GQLError.Error[] } | GQLError.Error,
  clientErrors?: ValidationResult,
  serverErrors?: object
) => {
  const error = ServerErrors.extractGQLError(
    isGQLError(gqlError) ? gqlError.graphQLErrors : gqlError
  );

  if (error && ServerErrors.isCommonError(error)) {
    return true;
  }

  const fieldRules = { ...validationRules };

  if (error) {
    if (ServerErrors.isValidationError(error)) {
      clientErrors && (clientErrors.general = error);
    } else {
      Object.assign(fieldRules, error);
      /** TODO: use Object entries */
      Vue.set(serverErrors, Object.keys(error)[0], Object.values(error)[0]);
    }
  }

  form.$touch();

  const errors = getErrors(form, fieldRules);

  if (form.$each?.$iter) {
    Object.assign(
      errors,
      Object.values(form.$each.$iter).map((item: any) =>
        getErrors(item, fieldRules)
      )
    );
  }

  if (clientErrors && !ServerErrors.isValidationError(error)) {
    clientErrors.fields = errors;
  }

  return !notValid(errors);
};

export const useValidation = <V extends object = any, S extends object = any>(
  validationErrors?: V = {},
  serverErrors?: S = {}
) => {
  const clientErrors = reactive({
    fields: reactive(validationErrors || {}),
    general: undefined
  } as unknown) as ValidationResult<V>;

  let BEErrors = reactive(serverErrors ?? {});

  const reset = () => {
    clientErrors.fields = validationErrors || ({} as any);
    clientErrors.general = undefined;
    BEErrors = reactive(serverErrors || {});
  };

  const validate = (
    form: Validation,
    errors?: { graphQLErrors: GQLError.Error[] } | GQLError.Error
  ) => {
    reset();
    return validateForm(form, errors, clientErrors, BEErrors);
  };

  return {
    errors: clientErrors,
    serverErrors: BEErrors,
    validate,
    reset
  };
};
