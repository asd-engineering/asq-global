import { GraphQLError } from 'graphql';
import i18n from '@/i18n/i18n-setup';
import VueI18n from 'vue-i18n';
import TranslateResult = VueI18n.TranslateResult;
import { Undefined } from '@/typings/global';

export namespace GQLLegacyError {
  export type ErrorExtension = {
    method: string;
    path: string;
    responseBody: GQLError.Error;
    responseHeaders: any;
    statusCode: number;
  };

  export type Error = GraphQLError & {
    extensions: ErrorExtension;
  };

  export const isError = (error: any): error is Error => {
    return error?.extensions && 'responseBody' in error.extensions;
  };
}

export namespace GQLError {
  export type Error = {
    entity: string;
    error_type: ServerErrors.ErrorType;
    key: string;
    meta: { [x: string]: any };
    status_code: number;
    text: string;
    uuid: string;
  };

  export const isError = (error: any): error is Error => {
    return error && 'status_code' in error;
  };
}

export namespace ServerErrors {
  export enum ErrorType {
    FIELD_VALIDATION = 'FIELD_VALIDATION',
    VALIDATION = 'VALIDATION'
  }

  export class Error {
    public message: TranslateResult;
    public meta: { [x: string]: any };

    public key: string;

    public status_code: number;

    constructor(public error: GQLError.Error) {
      this.message = error.key
        ? i18n.t(`common.errors.${error.key}`)
        : process.env.NODE_ENV === 'development'
        ? error.text
        : i18n.t('common.errors.something_wrong');
      this.meta = error.meta;
      this.key = error.key;
      this.status_code = error.status_code;
    }

    toString() {
      return this.message;
    }
  }

  export const isValidationError = (data: any): data is ServerErrors.Error =>
    data?.error?.error_type === ErrorType.VALIDATION;

  export const isCommonError = (data: any): data is ServerErrors.Error =>
    data?.error?.error_type &&
    ![ErrorType.VALIDATION, ErrorType.FIELD_VALIDATION].includes(
      data.error.error_type
    );

  export const extractGQLStatus = (
    data: Undefined<GQLLegacyError.Error | GQLError.Error>
  ) => {
    if (!data) {
      return data;
    }
    if (GQLLegacyError.isError(data)) {
      return data.extensions?.statusCode;
    }
    if (GQLError.isError(data)) {
      return data.status_code;
    }
  };

  const mapError = (
    item: GQLError.Error
  ): { [x: string]: ServerErrors.Error } | ServerErrors.Error => {
    const { error_type, entity } = item;
    if (error_type === ErrorType.FIELD_VALIDATION) {
      return {
        [entity]: new Error(item)
      };
    }
    return new ServerErrors.Error(item);
  };

  export const extractGQLError = (
    data?: GQLError.Error[] | GQLError.Error | GQLLegacyError.Error
  ) => {
    if (!data) {
      return data;
    }
    if (Array.isArray(data)) {
      const [item] = data;
      return mapError(
        GQLLegacyError.isError(item) ? item.extensions.responseBody : item
      );
    }
    return mapError(
      GQLLegacyError.isError(data) ? data.extensions.responseBody : data
    );
  };
}
