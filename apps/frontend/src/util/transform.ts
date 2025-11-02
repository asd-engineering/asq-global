import { snakeCase, camelCase } from 'change-case';

export const toKebabCase = <T extends { [x: string]: any }>(obj: T) => {
  return Object.entries(obj).reduce(
    (acc, [key, item]) => ({ ...acc, [snakeCase(key)]: item }),
    {}
  );
};

export const toCamelCase = <T extends { [x: string]: any }>(obj: T) => {
  return Object.entries(obj).reduce(
    (acc, [key, item]) => ({ ...acc, [camelCase(key)]: item }),
    {}
  );
};
