<template>
  <div class="increment-input">
    <div v-if="expectQuantity" class="content-count">
      <div class="count-manipulations">
        <i
          :class="[
            'fa-solid fa-circle-minus fa-sm',
            { disabled: minDisabled() }
          ]"
          @click="decrementCount"
        />
        <div class="input-place">
          <span v-if="isSelected" class="content-count-number">
            {{ count }}
          </span>
          <input
            v-if="!isSelected"
            name="incrementInput"
            type="number"
            min="0"
            step="1"
            :value="count"
            @input="updateInputValue"
            @keydown="onKeyDown"
          />
        </div>
        <i
          :class="[
            'fa-solid fa-circle-plus fa-sm',
            {
              disabled:
                isSelected ||
                (count === maxInventory && maxInventory !== 0) ||
                (maxInventory !== remainingInventory &&
                  remainingInventory === 0)
            }
          ]"
          @click="incrementCount"
        />
      </div>
    </div>
    <Popover
      v-if="expectQuantity && popoverContent && !($mq && $mq.phone)"
      :offset="[-135, -50]"
    >
      <div class="popover-icon">
        <i class="fa-solid fa-circle-question fa-xs" />
      </div>
      <div slot="content" class="popover-content">
        {{ popoverContent }}
      </div>
    </Popover>
    <WMButton
      v-if="buttonLabel"
      :key="isSelected"
      :clear="!isSelected"
      :disabled="isButtonDisabled"
      class="content-action"
      :color="buttonColor"
      small
      :icon-class-name="`${
        isSelected ? 'fa-solid fa-minus fa-xs' : 'fa-solid fa-plus fa-xs'
      }`"
      @click="onClick"
    >
      <span style="margin-left: 5px">
        {{
          isSelected
            ? $t('customer.space.additional_facilities.added')
            : buttonLabel
        }}
      </span>
    </WMButton>
  </div>
</template>

<script lang="ts">
import EventBus from '@/shared/services/eventBus';
import Popover from '@/components/Popover.vue';
import {
  defineComponent,
  onMounted,
  ref,
  watch,
  computed,
  PropType
} from '@vue/composition-api';
import { Translation } from '@/typings/general';

export default defineComponent({
  name: 'IncrementInput',
  components: { Popover },
  props: {
    buttonLabel: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    onClickAction: {
      type: Function,
      default: () => {}
    },
    onCountChanged: {
      type: Function as () => (val: number) => void,
      default: () => {}
    },
    expectQuantity: {
      type: Boolean,
      default: false
    },
    maxInventory: {
      type: [Number, Boolean],
      default: false
    },
    remainingInventory: {
      type: Number,
      default: 0
    },
    selected: {
      type: Number,
      default: 0
    },
    serviceId: {
      type: Number,
      default: null
    },
    inventoryEnabled: {
      type: Boolean,
      default: false
    },
    error: {
      type: Boolean,
      default: false
    },
    orderType: {
      type: String,
      default: ''
    },
    popoverContent: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    countUpdate: {
      type: Number,
      default: 0
    }
  },
  setup(props) {
    const isSelected = ref<boolean>(props.selected > 0);
    const count = ref<number>(props.selected);
    const buttonColor = ref<string>('');

    watch(
      () => props.countUpdate,
      newValue => {
        if (newValue) count.value = newValue;
      },
      { immediate: true }
    );

    /**
     * Define when the increment button is disabled. It is disabled when the service expects a quantity and:
     * - Max inventory limit for the service is not set and inventory is enabled
     * - Service quantity is 0
     * - Service quantity is greater than the max inventory limit
     */
    const isButtonDisabled = computed(() => {
      return (
        props.expectQuantity &&
        ((!props.maxInventory && props.inventoryEnabled) ||
          (!isSelected.value &&
            count.value !== 1 &&
            count.value > props.maxInventory &&
            props.maxInventory !== 0) ||
          (props.maxInventory !== false &&
            props.maxInventory !== props.remainingInventory &&
            props.remainingInventory === 0) ||
          count.value === 0)
      );
    });

    const incrementCount = (): void => {
      if (
        count.value === 999 ||
        isSelected.value ||
        (props.maxInventory !== 0 && count.value === props.maxInventory) ||
        (props.maxInventory !== props.remainingInventory &&
          props.remainingInventory === 0)
      ) {
        return;
      }

      count.value += 1;

      if (props.onCountChanged) {
        props.onCountChanged(count.value);
      }
    };

    const decrementCount = (): void => {
      if (isSelected.value && !props.error) return;
      count.value -= 1;

      if (count.value < 1) {
        isSelected.value = false;
        count.value = 0;
      }

      if (props.onCountChanged) {
        props.onCountChanged(count.value);
      }
    };

    const onKeyDown = e => {
      return [69, 187, 188, 189, 190].includes(e.keyCode) && e.preventDefault();
    };

    const updateInputValue = (e: any): void => {
      if (!e.target.value.length) {
        e.target.value = '0';
      } else if (e.target.value.length > 1 && e.target.value.startsWith('0')) {
        e.target.value = e.target.value.slice(1);
      } else if (e.target.value.length > 3) {
        e.target.value = e.target.value.slice(0, 3);
      }
      if (
        +e.target.value > props.maxInventory &&
        typeof props.maxInventory === 'number' &&
        props.inventoryEnabled
      ) {
        e.target.value = props.maxInventory.toString();
      }

      count.value = +e.target.value;

      if (props.onCountChanged) {
        props.onCountChanged(count.value);
      }
    };

    const onClick = (): void => {
      isSelected.value = !isSelected.value;
      if (isSelected.value && count.value === 0) {
        count.value = 1;
      }
      if (props.onClickAction) {
        props.onClickAction(isSelected.value, count.value);
      }
    };

    const minDisabled = (): boolean => {
      if (props.error) return false;
      else return isSelected.value || count.value === 0;
    };

    watch(
      () => props.error,
      () => {
        if (props.error) {
          isSelected.value = false;
          count.value = 0;
        }
      },
      { immediate: true }
    );

    watch(
      () => isSelected.value,
      () => {
        if (isSelected.value && count.value > 0) {
          buttonColor.value = 'danger';
        } else {
          buttonColor.value = 'accent';
        }
      },
      { immediate: true }
    );

    onMounted(() => {
      EventBus.$on('removeService', item => {
        if (item.reference_id === props.serviceId) {
          isSelected.value = false;
        }
      });
    });

    return {
      buttonColor,
      count,
      isButtonDisabled,
      isSelected,
      decrementCount,
      incrementCount,
      minDisabled,
      onClick,
      onKeyDown,
      updateInputValue
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/pages';

.increment-input {
  margin-bottom: 10px;
  @include mixins.flex-center-end;

  @media #{var.$small} {
    @include mixins.flex-column-center-end;
  }

  .content-action {
    @include mixins.font-14px-20lh-Medium;
    @include mixins.flex-center;
    width: 100px !important;
    padding: 0 !important;
    margin-left: 28px;

    @media #{var.$small} {
      margin-left: 0;
    }
  }

  .content-action.ui-button::v-deep.danger {
    border: var.$border-1-red-1;
    background-color: var.$white;
    color: var.$red-1;
    i {
      color: var.$red-1;
    }
  }

  .content-count {
    min-width: 100px;
    display: flex;
    position: relative;
    flex-direction: column;
    align-items: center;

    @media #{var.$small} {
      min-width: auto;
      margin-bottom: 20px;
    }
    .count-manipulations {
      display: flex;
      align-items: center;
    }
    .input-place {
      width: 40px;
      display: flex;
      justify-content: center;
      align-items: center;
    }
    .content-count-number {
      @include mixins.font-16px-22lh-Medium;
      width: 40px;
      display: inline-block;
      text-align: center;
    }
    input {
      position: relative;
      bottom: -1px;
      padding: 2px 0;
      border: none;
      border-bottom: 2px solid transparent;
      @include mixins.font-16px-22lh-Medium;
      width: 36px;
      text-align: center;
      -moz-appearance: textfield;

      &::-webkit-inner-spin-button,
      &::-webkit-outer-spin-button {
        -webkit-appearance: none;
        margin: 0;
      }

      &:focus {
        border-bottom: 2px solid var.$dark-1;
        border-left: none;
        border-right: none;
        border-top: none;
      }
    }
    i {
      cursor: pointer;
      &.disabled {
        cursor: not-allowed;
        opacity: 0.2;
      }
    }
  }
}

.popover-icon {
  position: relative;
  top: -13px;
  left: -6px;
  i {
    color: var.$blue-1;
  }
}
</style>
