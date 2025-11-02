import { Booking } from '@/generated-types/graphql.types';
import { SetupContext } from '@vue/composition-api';
import { BookingRoutes } from '@/Booking/booking.const';
import { createToastInterface } from 'vue-toastification';
import toastOptions from '@/config/plugins/vueToastificationOptions';

const toast = createToastInterface(toastOptions);

export const useSharePaymentLink = (
  booking: Booking,
  root: SetupContext['root'],
  prefix: string
): {
  setLink: () => Promise<void>;
} => {
  const setLink = async (): Promise<void> => {
    if (process.browser) {
      const link: string = `${window.location.origin}/${prefix}${BookingRoutes.BOOKING}${BookingRoutes.PAYMENT}/${booking.booking_hash}`;
      try {
        root.$copyText(link);
        toast.success(root.$i18n.t('booking.details.pay.share_to_pay.success'));
      } catch (e: any) {
        toast.error(root.$i18n.t('booking.details.pay.share_to_pay.error'));
      }
    }
  };
  return {
    setLink
  };
};

export type UseSharePaymentLinkType = ReturnType<typeof useSharePaymentLink>;
