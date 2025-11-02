<template>
  <div
    :id="`service-${item.system_service_id}`"
    :class="['medium-list-item', { 'no-slots': !hasSlotsBeenSelected }]"
  >
    <div class="content" :class="{ 'mobile-responsive': mobileResponsive }">
      <div :class="['content-left', { 'no-slots': !hasSlotsBeenSelected }]">
        <div
          :class="[
            'content-left__service',
            {
              error: errors.includes(item.system_service_id),
              'no-slots': !hasSlotsBeenSelected
            }
          ]"
        >
          <div :class="['content-left__service__content']">
            <i
              class="content-left__service__content__icon"
              :class="`fa-solid fa-${$t(
                `filter.facility.${item.system_service_name}.icon`
              )} fa-2xl`"
            />
            <div class="content-left__service__content__text">
              <span>
                {{ $t(`filter.facility.${item.system_service_name}.title`) }}
                <QuestionPopover
                  v-if="
                    $te(
                      `filter.facility.${item.system_service_name}.description`
                    )
                  "
                  :styles="'margin: 5px 5px 0'"
                  :description="
                    $t(
                      `filter.facility.${item.system_service_name}.description`
                    )
                  "
                />
                <QuestionPopover
                  v-if="item.description"
                  :styles="'margin: 5px 5px 0'"
                  :description="item.description"
                />
              </span>
            </div>
          </div>
        </div>
        <div class="content-left__extra-info">
          <span
            v-if="item.venue_service_order_type"
            class="content-left__extra-info__price"
          >
            {{ item.price | currency }}
            {{
              item.price > 0
                ? $t(
                    `filter.facility.order_type.${item.venue_service_order_type.toLowerCase()}`
                  )
                : ''
            }}
          </span>
          <span
            v-if="
              item.venue_service_id &&
              item.remaining_inventory !== undefined &&
              item.max_inventory
            "
            :class="[
              'content-left__extra-info__availability',
              { error: errors.includes(item.system_service_id) }
            ]"
          >
            {{
              $t('inventory_management.maximum_inventory_limit', {
                x: item.remaining_inventory
              })
            }}
          </span>
          <span
            v-if="item.is_mandatory"
            class="content-left__extra-info__required"
          >
            {{
              $t('customer.space.additional_facilities.required_extra_service')
            }}
          </span>
        </div>
      </div>
      <div
        v-if="item.venue_service_id && item.remaining_inventory !== undefined"
        class="content-right"
      >
        <IncrementInput
          :button-label="$t('customer.space.additional_facilities.price_label')"
          :inventory-enabled="item.is_inventory_enabled"
          :expect-quantity="item.expect_quantity"
          :on-click-action="onClickActionEvent"
          :on-count-changed="onCountChanged"
          :max-inventory="item.expect_quantity && item.max_inventory"
          :order-type="item.venue_service_order_type"
          :popover-content="
            $t(
              `inventory_management.modal.order_type.${item.venue_service_order_type.toLowerCase()}.description`
            )
          "
          :selected="item.selected"
          :remaining-inventory="item.remaining_inventory"
          :service-id="item.system_service_id"
          :error="errors.includes(item.system_service_id)"
        />
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import IncrementInput from '@/Space/components/IncrementInput.vue';
import QuestionPopover from '@/uikit/QuestionPopover.vue';
import { defineComponent, ref, watch } from '@vue/composition-api';

export default defineComponent({
  components: {
    IncrementInput,
    QuestionPopover
  },
  props: {
    item: {
      type: Object as () => any,
      required: true,
      default: () => {}
    },
    onClickAction: {
      type: Function,
      default: () => {}
    },
    hasSlotsBeenSelected: {
      type: Boolean,
      default: false
    },
    type: {
      type: String,
      default: ''
    },
    mobileResponsive: {
      type: Boolean,
      default: false
    },
    errors: {
      type: Array,
      default: () => []
    }
  },
  setup(props) {
    const count = ref<number>(1);

    const onCountChanged = (val: number): void => {
      if (val) count.value = val;
    };

    const onClickActionEvent = (value: any, count: any): void => {
      if (props.onClickAction) props.onClickAction(props.item, value, count);
    };

    watch(
      () => props.item.selected,
      () => {
        count.value = props.item.selected;
      },
      { immediate: true }
    );

    return {
      count,
      onClickActionEvent,
      onCountChanged
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.medium-list-item {
  @include mixins.font-18px-24lh-Regular;
  width: 100%;
  padding: 12px 0;

  &.no-slots {
    padding: 0;
  }

  .content {
    @include mixins.flex-center-between;

    &-left {
      @include mixins.flex-center-start;
      width: 60%;

      &.no-slots {
        width: 100%;
      }

      &__service {
        flex: 0 0 auto;
        @include mixins.flex-column-stretch;
        width: 33%;
        height: 80px;
        border: 2px solid var.$gray-border;
        border-radius: 10px;
        margin-right: 10px;
        box-shadow: var.$shadow-dark-6;

        @media #{var.$small} {
          width: 50%;
        }

        &.no-slots {
          margin: 0;
          box-shadow: unset;
          border-radius: unset;
          border: unset;
          width: 100%;
        }

        &.error {
          border: 2px solid var.$red-1 !important;
        }

        &__content {
          @include mixins.flex-column-center;
          margin: 0;
          border: none;
          padding: 5px 5px 0 0;
          width: 100%;
          height: 100%;
          position: relative;
          text-align: center;

          &__icon {
            font-size: 42px;
            position: absolute;
            z-index: -1;
            color: var.$blue-4;
          }

          &__text {
            display: contents;
            @include mixins.font-14px-20lh-Regular;
            color: var.$dark-1;
            text-shadow: 1px 1px 2px rgba(0, 0, 0, 0.2);
          }
        }
      }

      &__extra-info {
        @include mixins.flex-column-start;

        &__price {
          @include mixins.font-16px-22lh-Bold;
        }

        &__availability {
          @include mixins.font-16px-22lh-Regular;
        }

        &__required {
          @include mixins.font-14px-20lh-Italic;
          color: var.$red-1;
        }
      }
    }
    &-right {
      @include mixins.flex-center;
    }
  }
}
</style>
