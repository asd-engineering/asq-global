import { ErrorLink } from 'apollo-link-error';
import { GQLError, ServerErrors } from '@/util/graphql';
import { GraphQLError } from 'graphql';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
// import { configureScope, captureException } from '@sentry/vue';
import { createToastInterface } from 'vue-toastification';
import toastOptions from '@/config/plugins/vueToastificationOptions';

const toast = createToastInterface(toastOptions);

type APIResponse = { response: Response; data: any; status: number };

const isAPIError = (error: any): error is APIResponse =>
  error && 'data' in error;
const isAuthError = (error?: any): error is ServerErrors.Error =>
  error?.error?.status_code === 401 && error?.error?.entity === 'access';
const isNotFoundError = (error?: any): error is ServerErrors.Error =>
  error?.error?.status_code === 404;

export const errorHandler = (
  error: GQLError.Error | Error | GraphQLError[] | APIResponse,
  request?: any
) => {
  const serverError = ServerErrors.extractGQLError(
    isAPIError(error) ? error.data : error
  );

  if (isNotFoundError(serverError)) {
    globalThis.$router.push({ name: ROUTE_LIST_NAMES.ERRORS.NOT_FOUND });
  }

  if (isAPIError(error)) {
    /** TODO: add analytics */
    console.warn('Request url:', error.response.url);
    console.warn('Request body:', error);
    // if (process.env.NODE_ENV === 'production') {
    //   configureScope(scope => {
    //     scope.setExtra('serverError', serverError?.error);
    //     if (request) {
    //       scope.setExtra('serverRequest', JSON.stringify(request));
    //     }

    //     captureException(new Error(serverError?.toString()));
    //   });
    // }
  }

  if (
    process.env.NODE_ENV === 'production' &&
    serverError?.error?.entity === 'graphql'
  )
    return;

  if (serverError && ServerErrors.isCommonError(serverError)) {
    /** TODO: remove this once we decide how to show messages to users */
    if (process.env.NODE_ENV === 'production') {
      // configureScope(scope => {
      //   scope.setExtra('serverError', serverError.error);

      //   if (request) {
      //     scope.setExtra('serverRequest', request);
      //   }
      //   captureException(new Error(serverError.toString()));
      // });

      return;
    }
    toast.error(serverError.message);
  }

  if (process.browser && !navigator.onLine) {
    toast.error('Please check internet connection');
  }
};

export const GQLErrorHandler: ErrorLink.ErrorHandler = ({
  operation,
  forward,
  networkError,
  graphQLErrors
}) => {
  errorHandler(graphQLErrors ?? (networkError?.result as any), operation);
  forward(operation);
};
