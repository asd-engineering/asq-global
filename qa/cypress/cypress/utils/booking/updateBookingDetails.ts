import { backendUrl } from '@/utils/getConfig'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

const updateBookingDetails = (
  accessToken: string,
  bookingId: number,
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
): Chainable<Response<any>> => {
  return cy.request({
    method: 'POST',
    url: `${backendUrl}/graphql`,
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body: {
      operationName: 'updateBookingMeeting',
      query: `
            mutation updateBookingMeeting($id: Int!, $data: BookingMeetingUpdateInput!) {
              update_booking_meeting(booking_id: $id, input: $data) {
                booking_id
                booking_status
                meeting_name
                meeting_description
                __typename
              }
            }
          `,
      variables: {
        id: bookingId,
        data: {
          meeting_name: 'Meeting Name',
          meeting_description: 'Meeting Description',
          is_afterpay_requested: false,
        },
      },
    },
  })
}

export default updateBookingDetails
