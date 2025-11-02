<template>
  <section v-if="bookingSummary" class="booking-summary">
    <div v-if="bookingSummary.space" class="booking-summary-space">
      <img
        v-if="thumbnail"
        :src="thumbnail"
        alt="Space thumbnail"
        loading="lazy"
      />
      <div class="booking-summary-title">
        <strong class="booking-summary-title-ref"
          >{{ bookingSummary.space.internal_name }}
        </strong>
      </div>
    </div>
    <ul v-if="bookingSummary" class="booking-summary-list">
      <ListItem
        v-if="bookingSummary.space"
        :title="bookingDateTitle"
        icon-class="fa-solid fa-calendar-days fa-lg"
        :description="bookingRange.value"
        :right-label="spacePrice | currency"
        :has-price-not-set="!bookingRange"
        @click="onDateSectionClick"
      />
      <ListItem
        v-if="bookingSummary.attendees_selected_count"
        icon-class="fa-solid fa-person fa-lg"
        :title="
          $tc(
            'booking_summary.attendees',
            bookingSummary.attendees_selected_count
          )
        "
      >
      </ListItem>
      <ListItem
        v-if="configuration"
        icon-class="fa-solid fa-chair fa-lg"
        :right-label="configuration.price | currency"
        :has-price-not-set="!bookingRange"
        :title="
          configuration.configuration_type
            ? $t(
                `booking_summary.configurations.${configuration.configuration_type.toLowerCase()}.title`
              )
            : ''
        "
      />
      <ListDropdown
        v-for="(items, serviceType) in services"
        :key="serviceType"
        :expanded-mode="true"
      >
        <template #header>
          <ListItem
            icon-class="fa-solid fa-list fa-lg"
            :right-label="
              Object.values(items).reduce((acc, item) => item.price + acc, 0)
                | currency
            "
            :title="
              $tc(
                `booking_summary.${serviceType.toLowerCase()}.booker_title`,
                Object.keys(items).length
              )
            "
            expandable
          />
        </template>
        <template #items>
          <ListItem
            v-for="item in items"
            :key="item.name"
            icon-class="fa-solid fa-trash fa-xs"
            :right-label="item.price | currency"
            :title="
              $tc(
                `booking_summary.${item.service_type.toLowerCase()}.${
                  item.name
                }.title`,
                item.quantity
              )
            "
            @icon-click="removeService(item)"
          />
        </template>
      </ListDropdown>
      <ListItem
        v-if="
          bookingSummary.is_discount_applied || bookingSummary.is_coupon_applied
        "
        class="booking-summary-list__discount-total"
        :title="
          $tc(
            'customer.space.book_preview.discount_level',
            bookingSummary.discount_rate
          )
        "
        :right-label="bookingSummary.order.discount_total | currency"
      />
      <ListItem>
        <template #main-content>
          <div class="booking-summary-list__total">
            <p>
              <strong>{{ $t('booking_summary.summary.price.title') }}</strong>
              <span>
                · {{ $t('booking_summary.summary.price.description') }}</span
              >
            </p>
            <strong v-if="bookingRange">{{
              bookingSummary.total_vat_excl | currency
            }}</strong>
            <div v-else>
              <Popover>
                <div><i class="fa-solid fa-circle-question fa-sm" /></div>
                <div slot="content" class="selection-required-popover">
                  {{ $t('booking_summary.empty_price_popover') }}
                </div>
              </Popover>
            </div>
          </div>
        </template>
      </ListItem>
      <ListItem :border="false">
        <template #main-content>
          <div class="booking-summary-list__total">
            <p>
              <strong>{{ $t('booking_summary.summary.total.title') }}</strong>
              <span>
                · {{ $t('booking_summary.summary.total.description') }}</span
              >
            </p>
            <div v-if="bookingRange">
              <VATBreakdown
                :vat21="bookingSummary.vat_21"
                :vat9="bookingSummary.vat_9"
              />
            </div>
            <strong v-if="bookingRange">{{
              bookingSummary.total | currency
            }}</strong>
            <div v-else>
              <Popover>
                <div><i class="fa-solid fa-circle-question fa-sm" /></div>
                <div slot="content" class="selection-required-popover">
                  {{ $t('booking_summary.empty_price_popover') }}
                </div>
              </Popover>
            </div>
          </div>
        </template>
      </ListItem>
    </ul>
  </section>
</template>

<script lang="ts">
import { OrderItem, OrderItemType } from '@/generated-types/graphql.types';
import ListDropdown from '@/uikit/ListDropdown.vue';
import ListItem from '@/uikit/ListItem.vue';
import { computed, defineComponent, SetupContext } from '@vue/composition-api';
import { dateUnixTZ } from '@/util/dates';
import VATBreakdown from '@/Space/components/VATBreakdown.vue';
import { useBookingTimeSlots } from '@/util/dates';
import { SpaceOrderItemType } from '@/generated-types/graphql.types';
import { groupBy } from 'lodash';
import Popover from '@/components/Popover.vue';
import EventBus from '@/shared/services/eventBus';

export default defineComponent({
  components: {
    ListDropdown,
    ListItem,
    VATBreakdown,
    Popover
  },
  props: {
    bookingSummary: {
      type: Object as () => any,
      default: null
    },
    editable: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const spacePrice = computed(
      () =>
        props.bookingSummary?.order.order_items.find(
          item => item.order_item_type === OrderItemType.Space
        )?.price
    );

    const services = computed(() => {
      const allServices = props.bookingSummary?.order.order_items.filter(
        item => item.order_item_type === OrderItemType.Service
      );
      // all services are grouped by the service type
      return (
        allServices && groupBy(allServices, service => service?.service_type)
      );
    });

    const bookingDateTitle = computed(() => {
      const bookingDuration =
        (props.bookingSummary.slot_end - props.bookingSummary.slot_start) /
        3600;
      const bookingDay = dateUnixTZ(
        props.bookingSummary.slot_start,
        globalThis.$timezone
      );
      return bookingDuration
        ? bookingDay.format('D MMM YYYY')
        : root.$i18n.t('booking_summary.select_day');
    });

    const bookingRange = computed(() => {
      if (
        !props.bookingSummary.slot_start ||
        !props.bookingSummary.slot_end ||
        props.bookingSummary.slot_start === props.bookingSummary.slot_end
      )
        return '';
      return useBookingTimeSlots(props.bookingSummary, true);
    });

    const configuration = computed(() =>
      props.bookingSummary.order.order_items.find(
        item => item.order_item_type === OrderItemType.Configuration
      )
    );

    const removeService = (item: OrderItem) => {
      if (!props.editable) {
        return;
      }
      emit('removeService', item);
    };
    const thumbnail = computed(
      () =>
        `${props.bookingSummary.space?.space_images?.[0]?.image_url}?tr:w-72`
    );

    const onDateSectionClick = (): void => {
      emit('close');

      if (root.$mq.phone) {
        // Emit event to the WeekView.vue component
        EventBus.$emit('dateSectionClicked');
      }
    };

    return {
      bookingDateTitle,
      bookingRange,
      configuration,
      services,
      spacePrice,
      thumbnail,
      SpaceOrderItemType,
      onDateSectionClick,
      removeService
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking-summary {
  width: 100%;
  min-width: 300px;

  &-space {
    display: flex;
    align-items: center;
    padding: 14px;
    border: var.$border-1-gray;
    margin-bottom: 5px;
    border-radius: 4px;
    img {
      width: 72px;
      margin-right: 14px;
    }

    p {
      @include mixins.font-14px-20lh-Medium;
    }
  }

  &-title {
    display: flex;

    &-ref {
      margin-left: 5px;
      line-height: 20px;
    }
  }

  &-list {
    &__total {
      display: flex;
      justify-content: space-between;
      align-items: center;
      width: 100%;

      i {
        color: var.$blue-1;
      }

      p span {
        color: var.$dark-3;
      }

      .selection-required-popover {
        z-index: 9999;
        width: 200px;
        text-align: center;
        background-color: var.$white;
        box-shadow: var.$shadow-dark-2;
        border-radius: 4px;
        padding: 14px;
        color: var.$dark-1;
      }
    }

    &::v-deep {
      .configuration-item {
        img {
          width: 18px;
        }
      }
    }
    .list-dropdown::v-deep {
      i {
        right: -8px;
        top: 32%;
      }
    }
  }

  @media #{var.$small} {
    min-width: unset;
  }
}
</style>
