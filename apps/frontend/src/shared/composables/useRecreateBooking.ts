import {
  Booking,
  useCreateBookingMutation,
  useUpdateBookingMeetingMutation,
  CreateBookingMutation,
  CreateBookingMutationVariables,
  UpdateBookingMeetingMutation,
  UpdateBookingMeetingMutationVariables,
  SpaceBookingInputInput
} from '@/generated-types/graphql.types';
import { generateLegacyBooking } from '@/Booking/utils/bookings';
import { withAuthMutationHook } from '@/util/hooks';
import { UseMutationReturn } from '@vue/apollo-composable/dist/useMutation';

const createBooking: UseMutationReturn<
  CreateBookingMutation,
  CreateBookingMutationVariables
>['mutate'] = withAuthMutationHook<
  UseMutationReturn<CreateBookingMutation, CreateBookingMutationVariables>
>(useCreateBookingMutation);

export const useRecreateBooking = (): {
  recreateBooking: (booking: Booking) => Promise<any>;
} => {
  const { mutate: createBookingMutation } = createBooking({
    clientId: 'legacy'
  });
  const {
    mutate: addBookingMeeting
  }: UseMutationReturn<
    UpdateBookingMeetingMutation,
    UpdateBookingMeetingMutationVariables
  > = useUpdateBookingMeetingMutation({});

  const recreateBooking = async (booking: Booking): Promise<any> => {
    const newBooking: SpaceBookingInputInput = generateLegacyBooking(booking);
    const { data: createdBooking } = await createBookingMutation({
      input: newBooking
    });
    await addBookingMeeting({
      id: createdBooking?.mutationViewerApiKey?.postApiBookingSpace?.bookingId,
      data: {
        meeting_name: booking.meeting_name || '',
        meeting_description: booking.meeting_description,
        is_afterpay_requested: booking.is_afterpay_requested,
        order_meta: booking.order_meta
      }
    });
    return createdBooking;
  };

  return { recreateBooking };
};

export type UseRecreateBookingType = ReturnType<typeof useRecreateBooking>;
