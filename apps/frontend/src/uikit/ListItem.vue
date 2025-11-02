<template>
  <li
    :class="['list-item', { border: border }]"
    @click="$emit('click', $event)"
  >
    <slot name="main-content">
      <div
        v-if="iconClass"
        class="list-item__icon"
        @click="$emit('icon-click', $event)"
      >
        <i v-if="iconClass" :class="iconClass">
          <span v-if="newNotificationsCounter" class="red-dot">{{
            newNotificationsCounter
          }}</span>
          <span v-if="newChatMessagesCounter" class="red-dot">{{
            newChatMessagesCounter
          }}</span>
        </i>
      </div>
      <div v-if="iconSrc" class="list-item__icon">
        <img :src="iconSrc" alt="" loading="lazy" />
      </div>
      <div class="list-item-content">
        <p class="list-item-content__title">{{ title }}</p>
        <span v-if="description" class="list-item-content__description">
          {{ description }}
        </span>
      </div>
      <div
        v-if="(rightLabel || $slots.options) && !hasPriceNotSet"
        :class="['list-item__options', { expandable: expandable }]"
      >
        <span>{{ rightLabel }}</span>
        <slot name="options" />
      </div>
      <div
        v-else-if="(rightLabel || $slots.options) && hasPriceNotSet"
        :class="['list-item__options', { expandable: expandable }]"
      >
        <Popover>
          <div><i class="fa-solid fa-circle-question fa-sm" /></div>
          <div slot="content" class="selection-required-popover">
            {{ $t('booking_summary.empty_price_popover') }}
          </div>
        </Popover>
      </div>
    </slot>
  </li>
</template>

<script lang="ts">
import { defineComponent, PropType } from '@vue/composition-api';
import Popover from '@/components/Popover';
import { Translation } from '@/typings/general';

export default defineComponent({
  components: {
    Popover
  },
  props: {
    title: {
      type: [String, Object, Number] as PropType<Translation | number>,
      default: 'title'
    },
    border: {
      type: Boolean,
      default: true
    },
    description: {
      type: String,
      default: ''
    },
    iconClass: {
      type: String,
      default: ''
    },
    iconSrc: {
      type: String,
      default: ''
    },
    rightLabel: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    hasPriceNotSet: {
      type: Boolean,
      default: false
    },
    expandable: {
      type: Boolean,
      default: undefined
    },
    newNotificationsCounter: {
      type: Number,
      default: 0
    },
    newChatMessagesCounter: {
      type: Number,
      default: 0
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.list-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background-color: var.$white;
  font-size: 18px;
  padding: 9px 0;
  word-break: break-all;

  &.border {
    border-bottom: 1px solid var.$dark-4;
  }

  .fa-trash {
    transition: color 0.3s;
    &:hover {
      color: var.$red-1;
    }
  }

  &-content {
    flex-grow: 1;

    &__title {
      @include mixins.font-18px-24lh-Regular;
      color: var.$dark-1;
      margin-right: 15px;
      word-break: break-word;
    }
    &__description {
      @include mixins.font-14px-20lh-Regular;
      color: var.$dark-3;
      word-break: break-word;
    }
  }

  &__options {
    min-width: 80px;
    text-align: right;
    &.expandable {
      padding-right: 16px;
    }

    i {
      color: var.$blue-1;
    }

    span {
      white-space: nowrap;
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
  &__icon {
    display: flex;
    margin-right: 10px;
    cursor: pointer;
    width: 25px;
    position: relative;

    .red-dot {
      display: flex;
      position: absolute;
      width: 15px;
      height: 15px;
      border-radius: 50%;
      background-color: var.$red-1;
      border: var.$border-1-white;
      right: 20px;
      top: -5px;
      align-items: center;
      justify-content: center;
      font-size: 9px;
      color: var.$white;
    }

    .fa-solid {
      color: var.$dark-2;
    }
  }
}
</style>
