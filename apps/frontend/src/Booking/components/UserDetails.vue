<template>
  <section v-if="user" class="user-details">
    <header>
      <div v-if="user.givenName" class="user-details__given-name">
        <span>
          {{
            $tc('booking.details.host.title', +!isVendorView, {
              user: user.givenName
            })
          }}</span
        >
      </div>
      <WMButton
        v-if="booking && !isVendorView"
        icon-class-name="fa-solid fa-comment fa-ml"
        data-gtm="booking_details_contact_host_button"
        @click="createChat"
      >
        <span style="margin-left: 5px">
          {{ $t('booking.details.host.contact') }}
        </span>
      </WMButton>
    </header>
    <ul class="user-details__list" v-if="full">
      <ListItem v-if="user.email">
        <template #main-content>
          {{ user.email }}
        </template>
      </ListItem>
      <ListItem v-if="user.phone">
        <template #main-content>
          {{ user.phone }}
        </template>
      </ListItem>
      <ListItem
        v-if="
          booking.is_afterpay_requested &&
          booking.order.order_meta.organisation_name &&
          isVendorView
        "
      >
        <template #main-content>
          {{ booking.order.order_meta.organisation_name }}
        </template>
      </ListItem>
      <ListItem
        v-if="
          booking.is_afterpay_requested &&
          booking.order.order_meta.billing_address &&
          isVendorView
        "
      >
        <template #main-content>
          {{ booking.order.order_meta.billing_address }}
        </template>
      </ListItem>
      <ListItem
        v-if="
          booking.is_afterpay_requested &&
          booking.order.order_meta.kvk_number &&
          isVendorView
        "
      >
        <template #main-content>
          KvK: {{ booking.order.order_meta.kvk_number }}
        </template>
      </ListItem>
    </ul>
  </section>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import {
  GetAccountProfile,
  BookingChatDocument,
  Booking
} from '@/generated-types/graphql.types';
import { apolloClient } from '@/main';
import { ChatRoutes } from '@/Chat/chat.const';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import ListItem from '@/uikit/ListItem.vue';

export default defineComponent({
  components: {
    ListItem
  },
  props: {
    user: {
      type: Object as () => Omit<
        GetAccountProfile,
        'firstName' | 'lastName'
      > & {
        givenName?: string;
      },
      default: null
    },
    booking: {
      type: Object as () => Booking,
      default: null
    },
    full: Boolean,
    isVendorView: {
      type: Boolean,
      default: false
    }
  },
  setup(props) {
    const createChat = async () => {
      const { data, errors } = await apolloClient.query({
        query: BookingChatDocument,
        variables: { id: props.booking.booking_id },
        fetchPolicy: 'no-cache'
      });
      if (!errors && data?.get_chat) {
        globalThis.$router.push(
          useGetLocalizedPath(`${ChatRoutes.CHAT}/${data.get_chat.channel_id}`)
        );
      }
    };

    return {
      createChat
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.user-details {
  border: var.$border-2-dark-4;
  border-radius: 4px;
  padding: 20px;
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  &__given-name {
    span {
      @include mixins.font-20px-26lh-Regular;
    }
  }
  .ui-button {
    margin-left: 12px;
  }
  .list-item::v-deep {
    text-overflow: ellipsis;
    white-space: nowrap;
    overflow: hidden;
    &:last-child {
      border-bottom: 0;
      padding-bottom: 0;
    }
  }
}
</style>
