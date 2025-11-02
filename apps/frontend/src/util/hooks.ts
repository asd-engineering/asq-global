import { UseMutationOptions } from '@vue/apollo-composable';
import { useRequestPaymentLinkMutation } from '@/generated-types/graphql.types';
import { store } from '@/main';
import { reactive, watch, ref } from '@vue/composition-api';
import { AuthPopups } from '@/Authentication/authentication.const';

type GetMutationVariable<F> = F extends (
  options?: UseMutationOptions<infer R, infer T>
) => any
  ? UseMutationOptions<R, Omit<T, 'token'>>
  : F;
type GetDataFromMutation<T> = T extends (
  arg1: infer V,
  arg2: infer O
) => infer R
  ? (arg1: Omit<V, 'token'>, arg2: O) => R
  : T;

export function withAuthMutationHook<T extends (...args: any[]) => any>(
  queryHook: T
): {
  mutate: GetDataFromMutation<ReturnType<T>['mutate']>;
} {
  return (options?: GetMutationVariable<T>) => {
    let token;
    const { mutate, ...results } = queryHook(options);
    return {
      mutate: (variables, options) => {
        if (process.browser) {
          token = store.state.authentication.accessToken;
        }
        return mutate({ ...variables, token }, options);
      },
      ...results
    } as Omit<ReturnType<T>, 'mutate'> & {
      mutate: GetDataFromMutation<ReturnType<T>['mutate']>;
    };
  };
}

export function withAuthQueryHook<T extends (...args: any[]) => any>(
  queryHook: T
) {
  return (
    variables: T extends (variable: infer P) => any
      ? Partial<P>
      : any = {} as any,
    options?: T extends (...args: infer P) => any
      ? Partial<Required<P[1]>>
      : any
  ) => {
    const token = store.state.authentication.accessToken;
    const _variables = reactive({ ...variables, token });
    watch(
      () => variables,
      () => {
        Object.entries(variables).map(([key, value]) => {
          _variables[key] = value;
        });
      },
      { immediate: true }
    );

    return queryHook(_variables, options) as ReturnType<T>;
  };
}

/**
 *
 *
 * @export
 * @param {number} bookingId
 * @param {string} redirectUrl Relative path where user will be redirected to.
 * @returns
 */
export function usePaymentLink(bookingId: number, redirectUrl: string) {
  const url = process.browser ? `${window.location.origin}/${redirectUrl}` : '';
  const { mutate, onDone, loading } = useRequestPaymentLinkMutation({});

  onDone(({ data }) => {
    const paymentLink = data?.create_payment_link?.payment_link;

    if (paymentLink) window.location.replace(paymentLink);
  });

  return {
    pay: () =>
      mutate({
        data: { booking_id: bookingId, redirect_url: url }
      }),
    loading
  };
}

export const useResendTimer = root => {
  const timer = ref(0);
  let interval;

  const startTimer = () => {
    timer.value = 60;
    if (interval) clearInterval(interval);
    const countDown = () => {
      if (timer.value > 0) {
        timer.value -= 1;
      } else {
        clearInterval(interval);
      }
    };
    interval = setInterval(countDown, 1000);
  };

  watch(
    () => root.$route.query,
    ({ authPopup }) => {
      if (authPopup) {
        if (
          [
            AuthPopups.PHONE_LOGIN,
            AuthPopups.EMAIL_CONFIRMATION,
            AuthPopups.EMAIL_LOGIN,
            AuthPopups.PHONE_CONFIRMATION
          ].includes(authPopup)
        ) {
          startTimer();
        }
      }
    },
    { immediate: true }
  );

  return {
    startTimer,
    timer
  };
};
